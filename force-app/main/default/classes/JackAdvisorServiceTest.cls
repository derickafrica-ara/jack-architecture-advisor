@IsTest
private class JackAdvisorServiceTest {

    private static final String PLAYBOOK = '{"baseline":{"scenario":{"customer":"S&P Global"}},'
        + '"system_prompt":"You are Jack.",'
        + '"constraints":[{"key":"NO_SNOWFLAKE","title":"Snowflake is removed","keywords":["snowflake","zero copy"],'
        + '"recommendation":"Re-point zero copy.","analogy":"A window becomes a courier.",'
        + '"changes":[{"text":"Boundary 2 moves.","tag":"Assumption"}],'
        + '"stays":[{"text":"The gate stays.","tag":"Synthetic"}],'
        + '"tradeoff":"A copy to own.","new_risk":"Stale flag.","exit_criterion":"Freshness."},'
        + '{"key":"RATINGS_ISOLATED","title":"Ratings isolated","keywords":["ratings","own org"],'
        + '"recommendation":"Wall off Ratings.","analogy":"An embassy.","changes":[],"stays":[],'
        + '"tradeoff":"t","new_risk":"r","exit_criterion":"e"}]}';

    private class ClaudeMock implements HttpCalloutMock {
        Integer status;
        String stopReason;
        ClaudeMock(Integer status, String stopReason) { this.status = status; this.stopReason = stopReason; }
        public HttpResponse respond(HttpRequest req) {
            System.assertEquals('callout:Anthropic_API/v1/messages', req.getEndpoint());
            System.assertEquals('2023-06-01', req.getHeader('anthropic-version'));
            System.assert(req.getHeader('x-api-key') == null, 'the key must come from the Named Credential, not Apex');
            Map<String, Object> sent = (Map<String, Object>) JSON.deserializeUntyped(req.getBody());
            System.assertEquals('You are Jack.', sent.get('system'));
            HttpResponse res = new HttpResponse();
            res.setStatusCode(status);
            res.setBody('{"stop_reason":"' + stopReason + '","content":['
                + '{"type":"server_tool_use","id":"s1","name":"web_search","input":{"query":"data 360 zero copy"}},'
                + '{"type":"web_search_tool_result","tool_use_id":"s1","content":[{"type":"web_search_result","url":"https://www.salesforce.com/data/connectivity/zero-copy/","title":"Zero Copy"}]},'
                + '{"type":"text","text":"Recommendation: Re-point zero copy to Databricks. [Fact]","citations":[{"type":"web_search_result_location","url":"https://www.salesforce.com/data/connectivity/zero-copy/","title":"Zero Copy","cited_text":"Snowflake, Databricks"}]}'
                + ']}');
            return res;
        }
    }

    private static void usePlaybook() {
        JackPlaybook.cached = (Map<String, Object>) JSON.deserializeUntyped(PLAYBOOK);
    }

    @IsTest
    static void matchesConstraintByKeywords() {
        usePlaybook();
        System.assertEquals('NO_SNOWFLAKE', (String) JackPlaybook.match('We just lost Snowflake.').get('key'));
        System.assertEquals('RATINGS_ISOLATED', (String) JackPlaybook.match('Ratings moves to its own org').get('key'));
        System.assertEquals(null, JackPlaybook.match('The CEO wants it in two weeks'));
    }

    @IsTest
    static void claudeAnswerWithSources() {
        usePlaybook();
        Test.setMock(HttpCalloutMock.class, new ClaudeMock(200, 'end_turn'));
        Test.startTest();
        List<ResearchWithClaudeAction.Response> out = ResearchWithClaudeAction.research(
            new List<ResearchWithClaudeAction.Request>{ request('What if there is no Snowflake?') });
        Test.stopTest();
        System.assertEquals('CLAUDE', out[0].mode);
        System.assertEquals('NO_SNOWFLAKE', out[0].constraintKey);
        System.assert(out[0].recommendation.contains('[Fact]'));
        System.assert(out[0].sources.contains('https://www.salesforce.com/data/connectivity/zero-copy/'));
    }

    @IsTest
    static void fallsBackToPlaybookWhenCalloutFails() {
        usePlaybook();
        Test.setMock(HttpCalloutMock.class, new ClaudeMock(401, 'end_turn'));
        Test.startTest();
        JackAdvisorService.Answer a = JackAdvisorService.advise('No Snowflake any more');
        Test.stopTest();
        System.assertEquals('OFFLINE_PLAYBOOK', a.mode);
        System.assert(a.error.contains('401'));
        System.assert(a.text.startsWith('Recommendation: Re-point zero copy.'));
        System.assert(a.text.contains('- Boundary 2 moves. [Assumption]'));
    }

    @IsTest
    static void sourceLabelsAvoidBareDomainsAndJunk() {
        System.assertEquals('Zero Copy', JackAdvisorService.sourceLabel('Zero Copy', 'https://www.salesforce.com/zero-copy/'));
        System.assertEquals('2020 112', JackAdvisorService.sourceLabel('SEC.gov', 'https://www.sec.gov/newsroom/press-releases/2020-112'));
        System.assertEquals('34 88880', JackAdvisorService.sourceLabel('VerDate Mar<15>2010 20:26 Jun 07', 'https://www.sec.gov/files/rules/34-88880.pdf'));
        System.assertEquals('Source', JackAdvisorService.sourceLabel('', 'https://sec.gov'));
        System.assertEquals('Salesforce Unveils Zero Copy', JackAdvisorService.sourceLabel('Default',
            'https://investor.salesforce.com/news/2024/Salesforce-Unveils-Zero-Copy/default.aspx'));
    }

    @IsTest
    static void dropsWorkingNotesBeforeSearch() {
        Map<String, Object> body = (Map<String, Object>) JSON.deserializeUntyped(
            '{"stop_reason":"end_turn","content":['
            + '{"type":"text","text":"Need at least one search."},'
            + '{"type":"server_tool_use","id":"s1","name":"web_search","input":{"query":"zero copy"}},'
            + '{"type":"web_search_tool_result","tool_use_id":"s1","content":[{"type":"web_search_result","url":"https://www.salesforce.com/a","title":"A"}]},'
            + '{"type":"text","text":"Recommendation: keep zero copy. [Fact]","citations":[{"type":"web_search_result_location","url":"https://www.salesforce.com/a","title":"A"}]}'
            + ']}');
        JackAdvisorService.Answer a = new JackAdvisorService.Answer();
        JackAdvisorService.parse(body, a);
        System.assertEquals('Recommendation: keep zero copy. [Fact]', a.text);
        System.assert(a.sources.contains('https://www.salesforce.com/a'));

        body = (Map<String, Object>) JSON.deserializeUntyped(
            '{"stop_reason":"end_turn","content":[{"type":"text","text":"Thinking. Recommendation: x. [Synthetic]"}]}');
        a = new JackAdvisorService.Answer();
        JackAdvisorService.parse(body, a);
        System.assertEquals('Recommendation: x. [Synthetic]', a.text);
    }

    @IsTest
    static void replyCarriesFallbackNoteAnswerAndSources() {
        JackAdvisorService.Answer a = new JackAdvisorService.Answer();
        a.mode = 'OFFLINE_PLAYBOOK';
        a.error = 'System.CalloutException: Read timed out';
        a.text = 'Recommendation: keep it. [Fact]';
        String r = JackAdvisorService.reply(a);
        System.assert(r.startsWith('Live research is unavailable right now (System.CalloutException)'), r);
        System.assert(r.contains('Recommendation: keep it. [Fact]'));

        a.mode = 'CLAUDE';
        a.error = null;
        a.sources = '- Zero Copy: https://www.salesforce.com/data/connectivity/zero-copy/';
        r = JackAdvisorService.reply(a);
        System.assert(r.startsWith('Recommendation'), r);
        System.assert(r.endsWith('Sources:\n' + a.sources), r);
    }

    @IsTest
    static void unknownConstraintStillAsksClaude() {
        usePlaybook();
        Test.setMock(HttpCalloutMock.class, new ClaudeMock(200, 'end_turn'));
        Test.startTest();
        JackAdvisorService.Answer a = JackAdvisorService.advise('The CEO wants it in two weeks');
        Test.stopTest();
        System.assertEquals(null, a.constraintKey);
        System.assertEquals('CLAUDE', a.mode);
        System.assert(JackAdvisorService.buildUserMessage('The CEO wants it in two weeks', null).contains('PLAYBOOK ENTRY: none'));
    }

    @IsTest
    static void refusalIsHandled() {
        usePlaybook();
        Test.setMock(HttpCalloutMock.class, new ClaudeMock(200, 'refusal'));
        Test.startTest();
        JackAdvisorService.Answer a = JackAdvisorService.advise('No Snowflake');
        Test.stopTest();
        System.assert(a.text.startsWith('I can\'t help'));
    }

    @IsTest
    static void settingsHaveSafeDefaults() {
        JackAdvisorService.Settings s = JackAdvisorService.settings();
        System.assert(s.timeoutMs <= 120000);
        System.assert(String.isNotBlank(s.model));
    }

    private static ResearchWithClaudeAction.Request request(String q) {
        ResearchWithClaudeAction.Request r = new ResearchWithClaudeAction.Request();
        r.question = q;
        return r;
    }
}
