class ComboTracker:
    def __init__(self):
        self.count = 0
        self.timer = 0
        self.window = 60            # 1 秒（原 90）
        self.max_multiplier = 4     # 上限 4x（原 5）
        self.kills_per_tier = 8     # 每 8 杀升一档（原 5）

    def feed(self, kill_count):
        if kill_count > 0:
            self.count += kill_count
            self.timer = self.window
        elif self.timer > 0:
            self.timer -= 1
            if self.timer == 0:
                self.count = 0
        return self.multiplier

    @property
    def multiplier(self):
        return min(1 + self.count // self.kills_per_tier, self.max_multiplier)

    def reset(self):
        self.count = 0
        self.timer = 0