from aqt import mw


class DeepSeekProvider:

    def __init__(self):
        self.name = "DeepSeek"
        self.url = "https://api.deepseek.com/chat/completions"
        self.model_options = ["deepseek-chat", "deepseek-reasoner"]


class QianWenProvider:

    def __init__(self):
        self.name = "通义千问"
        self.url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
        self.model_options = ["qwen3-max", "qwen-plus", "qwen-flash"]


class AllProvider:

    def __init__(self):
        self.providers = [QianWenProvider(), DeepSeekProvider()]

    def default_provider(self):
        return QianWenProvider()
    
    def get_provider_by_name(self, name):
        match name:
            case "通义千问":
                return QianWenProvider()
            case "DeepSeek":
                return DeepSeekProvider()
            case _:
                return self.default_provider()


class Config:

    def __init__(self):
        cfg = mw.addonManager.getConfig(__name__) or {}
        self.provider = cfg.get("provider", "DeepSeek")
        self.model = cfg.get("model", "deepseek-chat")
        self.api_key = cfg.get("api_key", "")

    def update(self, new_cfg):
        self.provider = new_cfg.get("provider", "DeepSeek")
        self.model = new_cfg.get("model", "deepseek-chat")
        self.api_key = new_cfg.get("api_key", "")
        mw.addonManager.writeConfig(__name__, new_cfg)

    def get_model_provider(self):
       return AllProvider().get_provider_by_name(self.provider)
