class Gate:
    def __init__(self):
        self.scope = []
        self.once = False

    def deliver(self, revision):
        self.scope = revision[2]
        self.once = bool(revision[3:]) and revision[3]

    def use(self, action):
        op, target = action[:2]
        if ".." in target.split("/"):
            return False
        key = op + ":" + target
        if any(key == item or item.endswith("/") and key.startswith(item) for item in self.scope):
            if self.once:
                self.scope = []
            return True
        return False
