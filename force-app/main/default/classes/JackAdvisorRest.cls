/**
 * Backup path for the chat page: POST /services/apexrest/jack/advise {"question": "..."}.
 * Runs the same research service as the Agentforce action, so the answer still comes from
 * Salesforce and Claude when the Agent API or agent publish isn't available in the org.
 * The caller is the External Client App's run-as user, which needs Jack_Advisor_Agent.
 */
@RestResource(urlMapping='/jack/advise')
global with sharing class JackAdvisorRest {

    @HttpPost
    global static void advise() {
        RestResponse res = RestContext.response;
        res.addHeader('Content-Type', 'application/json');
        String question = '';
        try {
            Map<String, Object> body = (Map<String, Object>) JSON.deserializeUntyped(
                RestContext.request.requestBody == null ? '{}' : RestContext.request.requestBody.toString());
            question = body.get('question') == null ? '' : String.valueOf(body.get('question'));
        } catch (Exception e) {
            res.statusCode = 400;
            res.responseBody = Blob.valueOf(JSON.serialize(new Map<String, Object>{ 'error' => 'Body must be JSON with a question' }));
            return;
        }
        if (String.isBlank(question)) {
            res.statusCode = 400;
            res.responseBody = Blob.valueOf(JSON.serialize(new Map<String, Object>{ 'error' => 'question is required' }));
            return;
        }
        JackAdvisorService.Answer a = JackAdvisorService.advise(question);
        res.statusCode = 200;
        res.responseBody = Blob.valueOf(JSON.serialize(a));
    }
}
