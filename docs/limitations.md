# Limitations

- The prototype provides general guidance for five crops in three languages. References support sample content, which still requires review by Maharashtra-based agricultural experts.
- The voice interfaces depend on microphone permission, a secure context and browser support. Default recognition may use an internet service. Local AI can transcribe with cached models offline. Both modes use gTTS playback, which needs access to Google Translate. Browser fallback depends on a voice for the selected language.
- Recognition of accents, speech in noisy fields and code-switching varies. Local AI requires review of every Marathi and Hindi transcript before submission. English uses Whisper diagnostics to decide when review is necessary.
- The optional MiniLM index is small, with an explicit relevance threshold and a bounded corpus. Similar symptom descriptions may retrieve overlapping entries. Context and recognized topic constrain the choice, and low relevance prompts for more information.
- Agricultural Qwen replies use validated passages. The same small model can generate short general replies, which may contain mistakes. The app can cite encyclopedia excerpts and separately calls authorized providers for live weather and market data. General generation has no live facts source.
- CPU latency depends on the machine. The first download takes extra time. During one AI request, the next request receives a busy message. Sessions are temporary and are lost on restart.
- The app serves prototype traffic. Before field deployment, review privacy and voluntary consent for any pilot measurements, review regional terminology, and test HTTPS and speech on the intended devices.
