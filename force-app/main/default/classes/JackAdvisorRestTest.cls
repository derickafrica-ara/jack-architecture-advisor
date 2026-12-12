@IsTest
private class JackAdvisorRestTest {

    private class ClaudeMock implements HttpCalloutMock {
        public HttpResponse respond(HttpRequest req) {
            HttpResponse r = new HttpResponse();
            r.setStatusCode(200);
            r.setBody('{"stop_reason":"end_turn","content":[{"type":"text","text":"Recommendation: keep Ratings separate. [Fact]"}]}');
            return r;
        }
    }

    private static void call(String body) {
        RestRequest req = new RestRequest();
        req.requestURI = '/services/apexrest/jack/advise';
        req.httpMethod = 'POST';
        req.requestBody = body == null ? null : Blob.valueOf(body);
        RestContext.request = req;
        RestContext.response = new RestResponse();
        JackAdvisorRest.advise();
    }

    @IsTest
    static void returnsAnswerJson() {
        Test.setMock(HttpCalloutMock.class, new ClaudeMock());
        Test.startTest();
        call('{"question":"Ratings moves to its own org"}');
        Test.stopTest();
        System.assertEquals(200, RestContext.response.statusCode);
        Map<String, Object> out = (Map<String, Object>) JSON.deserializeUntyped(RestContext.response.responseBody.toString());
        System.assertNotEquals(null, out.get('text'));
        System.assertNotEquals(null, out.get('mode'));
    }

    @IsTest
    static void rejectsMissingQuestion() {
        call('{}');
        System.assertEquals(400, RestContext.response.statusCode);
        call('not json');
        System.assertEquals(400, RestContext.response.statusCode);
    }
}
