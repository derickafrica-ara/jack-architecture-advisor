/**
 * Calls Claude through the Anthropic Messages API, using the web search tool and Jack's playbook.
 * The API key is injected by the Anthropic_API Named Credential (x-api-key header from the
 * External Credential); it never appears in Apex, in a prompt, or in a log line.
 */
public with sharing class JackAdvisorService {

    public class Answer {
        public String text;
        public String sources = '';
        public String constraintKey;
        public String mode;      // CLAUDE or OFFLINE_PLAYBOOK
        public String error;
        public String model;
    }

    public class Settings {
        public String model = 'claude-opus-5-5';
        public String effort = 'low';
        public Integer maxSearches = 3;
        public Integer maxTokens = 4000;
        public Integer timeoutMs = 110000;
    }

    @TestVisible
    static Settings settings() {
        Settings s = new Settings();
        Jack_Advisor_Setting__mdt row = Jack_Advisor_Setting__mdt.getInstance('Default');
        if (row != null) {
            if (String.isNotBlank(row.Model__c)) { s.model = row.Model__c; }
            if (String.isNotBlank(row.Effort__c)) { s.effort = row.Effort__c; }
            if (row.Max_Searches__c != null) { s.maxSearches = row.Max_Searches__c.intValue(); }
            if (row.Max_Tokens__c != null) { s.maxTokens = row.Max_Tokens__c.intValue(); }
            if (row.Timeout_Ms__c != null) { s.timeoutMs = Math.min(120000, row.Timeout_Ms__c.intValue()); }
        }
        return s;
    }

    /** Same shape as jack/advisor.py user_message(). */
    public static String buildUserMessage(String question, Map<String, Object> entry) {
        List<String> parts = new List<String>{ 'BASELINE:', JSON.serialize(JackPlaybook.baseline()) };
        if (entry != null) {
            parts.addAll(new List<String>{ '', 'PLAYBOOK ENTRY:', JSON.serialize(entry) });
        } else {
            parts.addAll(new List<String>{ '', 'PLAYBOOK ENTRY: none. Reason from the baseline.' });
        }
        parts.addAll(new List<String>{ '', 'QUESTION:', question.trim() });
        return String.join(parts, '\n');
    }

    /** The exact text the agent shows: a fallback note when research failed, the answer, then sources. */
    public static String reply(Answer a) {
        List<String> parts = new List<String>();
        if (a.mode == 'OFFLINE_PLAYBOOK') {
            String reason = a.error == null ? '' : ' (' + a.error.substringBefore(':') + ')';
            parts.add('Live research is unavailable right now' + reason + ', so this is my prepared answer.');
        }
        parts.add(a.text == null ? '' : a.text);
        if (String.isNotBlank(a.sources)) {
            parts.add('Sources:\n' + a.sources);
        }
        return String.join(parts, '\n\n');
    }

    public static Answer advise(String question) {
        Answer a = new Answer();
        Map<String, Object> entry = JackPlaybook.match(question);
        a.constraintKey = entry == null ? null : (String) entry.get('key');
        Settings s = settings();
        a.model = s.model;

        List<Object> messages = new List<Object>{
            new Map<String, Object>{ 'role' => 'user', 'content' => buildUserMessage(question, entry) }
        };
        try {
            Map<String, Object> body = call(s, messages);
            // A long server-tool turn can pause; send it back once so the server continues it.
            if (body.get('stop_reason') == 'pause_turn') {
                messages.add(new Map<String, Object>{ 'role' => 'assistant', 'content' => body.get('content') });
                body = call(s, messages);
            }
            if (body.get('stop_reason') == 'refusal') {
                a.mode = 'CLAUDE';
                a.text = 'I can\'t help with that one. Ask me how the architecture should adapt to a change.';
                return a;
            }
            parse(body, a);
            a.mode = 'CLAUDE';
            if (String.isBlank(a.text)) { throw new CalloutException('empty answer'); }
        } catch (Exception e) {
            a.error = e.getTypeName() + ': ' + e.getMessage().left(200);
            a.mode = 'OFFLINE_PLAYBOOK';
            // Shows in the agent user's debug log (make org-trace, then make org-logs).
            System.debug(LoggingLevel.ERROR, 'JACK callout failed for ' + UserInfo.getUserName() + ': ' + a.error);
            a.text = entry == null
                ? 'I couldn\'t reach Claude for live research, and this isn\'t one of my prepared constraints. Try one of: Ratings in its own org, no Snowflake, or Claude only.'
                : JackPlaybook.offlineAnswer(entry);
        }
        return a;
    }

    private static Map<String, Object> call(Settings s, List<Object> messages) {
        Map<String, Object> searchTool = new Map<String, Object>{
            'type' => 'web_search_20260318', 'name' => 'web_search', 'max_uses' => s.maxSearches
        };
        List<Object> domains = JackPlaybook.allowedDomains();
        if (!domains.isEmpty()) {
            searchTool.put('allowed_domains', domains); // primary sources only (playbook/sources.yaml)
        }
        Map<String, Object> payload = new Map<String, Object>{
            'model' => s.model,
            'max_tokens' => s.maxTokens,
            'system' => JackPlaybook.systemPrompt(),
            'messages' => messages,
            'output_config' => new Map<String, Object>{ 'effort' => s.effort },
            'fallbacks' => 'default',
            'tools' => new List<Object>{
                searchTool
            }
        };
        HttpRequest req = new HttpRequest();
        req.setEndpoint('callout:Anthropic_API/v1/messages');
        req.setMethod('POST');
        req.setTimeout(s.timeoutMs);
        req.setHeader('Content-Type', 'application/json');
        req.setHeader('anthropic-version', '2023-06-01');
        req.setHeader('anthropic-beta', 'server-side-fallback-2026-07-01');
        req.setBody(JSON.serialize(payload));
        HttpResponse res = new Http().send(req);
        if (res.getStatusCode() != 200) {
            throw new CalloutException('Anthropic API returned ' + res.getStatusCode() + ' ' + String.valueOf(res.getBody()).left(160));
        }
        return (Map<String, Object>) JSON.deserializeUntyped(res.getBody());
    }

    /**
     * A readable label for a source link. Agentforce redacts a bare domain written as text
     * (a title like "SEC.gov"), and PDF titles can be junk, so those get a label from the URL path.
     */
    @TestVisible
    static String sourceLabel(String title, String url) {
        String t = title == null ? '' : title.normalizeSpace();
        Boolean bad = String.isBlank(t) || !t.contains(' ') || t.length() > 110
            || t.startsWith('VerDate') || !t.isAsciiPrintable();
        if (!bad) { return t; }
        String path = url == null ? '' : url.substringAfter('://').substringAfter('/').substringBefore('?');
        List<String> parts = new List<String>();
        for (String p : path.split('/')) { if (String.isNotBlank(p)) { parts.add(p); } }
        // index.html, default.aspx and the like say nothing: use the folder name instead.
        while (parts.size() > 1 && new Set<String>{ 'default', 'index', 'home', 'main' }
                .contains(parts[parts.size() - 1].substringBeforeLast('.').toLowerCase())) {
            parts.remove(parts.size() - 1);
        }
        if (parts.isEmpty()) { return 'Source'; }
        String last = parts[parts.size() - 1].substringBeforeLast('.').replace('-', ' ').replace('_', ' ').normalizeSpace();
        return String.isBlank(last) ? 'Source' : last.capitalize();
    }

    @TestVisible
    static void parse(Map<String, Object> body, Answer a) {
        List<String> text = new List<String>();
        Map<String, String> sources = new Map<String, String>();   // cited by the answer
        Map<String, String> searched = new Map<String, String>();  // returned by search, maybe not cited
        for (Object o : (List<Object>) body.get('content')) {
            Map<String, Object> block = (Map<String, Object>) o;
            String blockType = (String) block.get('type');
            if (blockType == 'server_tool_use' || blockType == 'web_search_tool_result') {
                text.clear(); // text before a search is Claude's working note, not the answer
            }
            if (blockType == 'text') {
                text.add((String) block.get('text'));
                Object cites = block.get('citations');
                if (cites instanceof List<Object>) {
                    for (Object c : (List<Object>) cites) {
                        Map<String, Object> cm = (Map<String, Object>) c;
                        if (cm.get('url') != null && !sources.containsKey((String) cm.get('url'))) {
                            sources.put((String) cm.get('url'), (String) cm.get('title'));
                        }
                    }
                }
            } else if (blockType == 'web_search_tool_result' && block.get('content') instanceof List<Object>) {
                for (Object r : (List<Object>) block.get('content')) {
                    Map<String, Object> rm = (Map<String, Object>) r;
                    if (rm.get('url') != null && !searched.containsKey((String) rm.get('url'))) {
                        searched.put((String) rm.get('url'), (String) rm.get('title'));
                    }
                }
            }
        }
        a.text = String.join(text, '').trim();
        // Safety net: the answer format starts at "Recommendation".
        Integer start = a.text.indexOf('Recommendation');
        if (start > 0) { a.text = a.text.substring(start); }
        // List only what the answer cites; fall back to the top search results if nothing was cited.
        if (sources.isEmpty()) {
            for (String url : searched.keySet()) {
                if (sources.size() == 3) { break; }
                sources.put(url, searched.get(url));
            }
        }
        List<String> lines = new List<String>();
        for (String url : sources.keySet()) {
            if (lines.size() == 6) { break; }
            lines.add('- ' + sourceLabel(sources.get(url), url) + ': ' + url);
        }
        a.sources = String.join(lines, '\n');
    }
}
