apiVersion: v1
kind: ConfigMap
metadata:
  name: {{ .Release.Name }}-config
data:
  LLMOPS_ENVIRONMENT: {{ .Values.config.environment | quote }}
  LLMOPS_DEFAULT_MODEL_PROVIDER: {{ .Values.config.defaultModelProvider | quote }}
  LLMOPS_PROMPT_VERSION: {{ .Values.config.promptVersion | quote }}
