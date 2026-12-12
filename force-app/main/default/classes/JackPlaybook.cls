/**
 * Jack's playbook: the baseline architecture, the preloaded changed constraints and the
 * system prompt, read from the JackPlaybook static resource (generated from playbook/*.yaml).
 * match() mirrors jack/playbook.py so the org and the laptop pick the same constraint.
 */
public with sharing class JackPlaybook {

    @TestVisible private static Map<String, Object> cached;

    public static Map<String, Object> load() {
        if (cached == null) {
            StaticResource sr = [SELECT Body FROM StaticResource WHERE Name = 'JackPlaybook' LIMIT 1];
            cached = (Map<String, Object>) JSON.deserializeUntyped(sr.Body.toString());
        }
        return cached;
    }

    public static Map<String, Object> baseline() {
        return (Map<String, Object>) load().get('baseline');
    }

    public static String systemPrompt() {
        return (String) load().get('system_prompt');
    }

    public static List<Object> allowedDomains() {
        Object d = load().get('allowed_domains');
        return d == null ? new List<Object>() : (List<Object>) d;
    }

    public static List<Object> constraints() {
        return (List<Object>) load().get('constraints');
    }

    @TestVisible
    static String normalize(String text) {
        String s = text == null ? '' : text.toLowerCase();
        s = s.replaceAll('[^a-z0-9]+', ' ').trim();
        return ' ' + s + ' ';
    }

    /** The constraint whose keywords appear most in the question; ties go to the longest keyword. */
    public static Map<String, Object> match(String question) {
        String q = normalize(question);
        Map<String, Object> best = null;
        Integer bestHits = 0;
        Integer bestLen = 0;
        for (Object o : constraints()) {
            Map<String, Object> c = (Map<String, Object>) o;
            Integer hits = 0;
            Integer longest = 0;
            for (Object k : (List<Object>) c.get('keywords')) {
                String kw = (String) k;
                if (q.contains(normalize(kw))) {
                    hits++;
                    longest = Math.max(longest, kw.length());
                }
            }
            if (hits > bestHits || (hits == bestHits && hits > 0 && longest > bestLen)) {
                best = c;
                bestHits = hits;
                bestLen = longest;
            }
        }
        return best;
    }

    /** The prepared answer in Jack's format, used when the Claude callout can't run. */
    public static String offlineAnswer(Map<String, Object> c) {
        List<String> lines = new List<String>{
            'Recommendation: ' + ((String) c.get('recommendation')).trim(),
            'In plain terms: ' + ((String) c.get('analogy')).trim(),
            'What changes:'
        };
        lines.addAll(bullets((List<Object>) c.get('changes')));
        lines.add('What stays:');
        lines.addAll(bullets((List<Object>) c.get('stays')));
        lines.add('Tradeoff: ' + ((String) c.get('tradeoff')).trim());
        lines.add('New risk: ' + ((String) c.get('new_risk')).trim());
        lines.add('Exit criterion touched: ' + ((String) c.get('exit_criterion')).trim());
        return String.join(lines, '\n');
    }

    private static List<String> bullets(List<Object> items) {
        List<String> out = new List<String>();
        for (Object o : items) {
            Map<String, Object> i = (Map<String, Object>) o;
            out.add('- ' + (String) i.get('text') + ' [' + (String) i.get('tag') + ']');
        }
        return out;
    }
}
