/**
 * Agentforce action: "Research with Claude". Takes the panel's changed constraint and returns
 * Jack's recommendation, researched by Claude on public sources and grounded in the playbook.
 * If Claude can't be reached it returns the prepared playbook answer and says so in mode.
 */
public with sharing class ResearchWithClaudeAction {

    public class Request {
        @InvocableVariable(label='Question' description='The changed constraint or question, in the user\'s words' required=true)
        public String question;
    }

    public class Response {
        @InvocableVariable(label='Reply' description='The full reply to show the user, word for word: fallback note if any, the recommendation, then sources')
        public String reply;
        @InvocableVariable(label='Recommendation' description='Jack\'s answer in the fixed format, every claim tagged Fact, Assumption or Synthetic')
        public String recommendation;
        @InvocableVariable(label='Sources' description='Public sources Claude used, one per line')
        public String sources;
        @InvocableVariable(label='Constraint key' description='The preloaded constraint matched, or blank')
        public String constraintKey;
        @InvocableVariable(label='Mode' description='CLAUDE for live research, OFFLINE_PLAYBOOK if the callout failed')
        public String mode;
        @InvocableVariable(label='Error' description='Why the callout failed, for audit only')
        public String error;
    }

    @InvocableMethod(label='Research with Claude' description='Recommend how the architecture should adapt to a changed constraint, researched by Claude with web search.' callout=true)
    public static List<Response> research(List<Request> requests) {
        List<Response> out = new List<Response>();
        for (Request r : requests) {
            JackAdvisorService.Answer a = JackAdvisorService.advise(r.question == null ? '' : r.question);
            Response res = new Response();
            res.reply = JackAdvisorService.reply(a);
            res.recommendation = a.text;
            res.sources = a.sources;
            res.constraintKey = a.constraintKey;
            res.mode = a.mode;
            res.error = a.error;
            out.add(res);
        }
        return out;
    }
}
