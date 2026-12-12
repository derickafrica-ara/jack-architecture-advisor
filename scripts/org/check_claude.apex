// make org-check: one live call through the Named Credential, as the running user.
JackAdvisorService.Answer a = JackAdvisorService.advise('What if Snowflake is removed? How should the architecture adapt?');
System.debug('JACK mode=' + a.mode + ' model=' + a.model + ' constraint=' + a.constraintKey + ' error=' + a.error);
System.debug('JACK text=' + (a.text == null ? '' : a.text.left(400)));
System.debug('JACK sources=' + a.sources);
