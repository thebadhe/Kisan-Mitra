# Limitations

- The prototype provides general guidance for five crops in three languages. References support sample content, which still requires review by Maharashtra-based agricultural experts.
- The voice interfaces depend on microphone permission, a secure context, browser support, and available synthesis voices. Default recognition may use an internet service. Local AI can transcribe with cached models offline, while the browser may still need an online synthesis voice.
- Recognition of accents, speech in noisy fields, and code-switching varies. Confidence is a routing signal. Review the transcript on uncertain turns before sending it.
- The optional MiniLM index is small, with an explicit relevance threshold and a bounded corpus. Similar symptom descriptions may retrieve overlapping entries. Context and recognized topic constrain the choice, and low relevance prompts for more information.
- Qwen assembles validated passages. Agricultural coverage is limited to the knowledge corpus. The model has no access to instruments, a field visit, current market data or a live forecast.
- CPU latency depends on the machine. The first download takes extra time. During one AI request, the next request receives a busy message. Sessions are temporary and are lost on restart.
- The app serves prototype traffic. Before field deployment, review privacy and voluntary consent for any pilot measurements, review regional terminology, and test HTTPS and speech on the intended devices.
