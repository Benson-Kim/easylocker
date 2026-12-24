class InvalidRuleInputError(ValueError):
    """The caller broke a rule's contract. The message never contains the offending value."""
