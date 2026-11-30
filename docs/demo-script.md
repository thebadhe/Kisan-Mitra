# Three-minute demo

Before presenting, run the Local AI Compose command from the [README](../README.md), prepare the model cache, and open **http://localhost:3000**. Select Marathi and clear the conversation. Check the microphone and speakers on the presentation device with the steps below.

| Time | Show | Say |
| --- | --- | --- |
| 0:00–0:25 | Point to the language switch and the Local AI mode bar. Click **स्वागत ऐका**. | Kisan Mitra lets farmers ask questions in Marathi, Hindi or English. The mode bar shows which speech and answer providers are active. |
| 0:25–1:20 | Record **माझ्या टोमॅटोच्या पानांवर पिवळे डाग पडत आहेत. काय करू?**. Review and send. Then record **जुन्या पानांवर आहेत.** Review and send. | The app asks which leaves are affected and remembers that the crop is tomato. The answer suggests checks from the demo knowledge base. |
| 1:20–1:40 | Replay the follow-up answer and press **आवाज थांबवा** while it is speaking. | Farmers can replay the answer and stop playback before asking the next question. |
| 1:40–2:15 | Send **Delhi che temperature** or **आज पुण्यात पाऊस पडेल का?**. Point to the source, date and retrieval time. | This comes from Open-Meteo. A quickly repeated request can show the earlier retrieval time as a cache hit. |
| 2:15–2:40 | Send **शेतकऱ्यांसाठी कोणत्या सरकारी योजना उपलब्ध आहेत?** and show its official links. Switch the language to Hindi and then English. | Government lookups link to the official pages. Mandi prices require a configured data.gov.in key. |
| 2:40–3:00 | Show the answer source and the demonstration notice. | The crop guidance needs local expert review. The next step is testing recognition and usefulness with farmers on their own phones. |

If a recording requires correction, show the correction before sending. If microphone access fails, type the same questions. If a live provider fails, show the availability message and the official reference link.

## Physical microphone and Marathi pronunciation

1. Start Local AI mode and open **http://localhost:3000** in Chrome or Edge on the actual presentation device. Select **मराठी**, choose the intended microphone and speakers in the operating system, and allow microphone access at localhost. Confirm the mode bar shows Indic Conformer and Google speech.
2. Click **स्वागत ऐका**. Listen for clear pronunciation of **नमस्कार** and **शेतकरी मित्रांनो**. Check that the voice is audible at the presentation volume. Stop playback.
3. Tap the microphone, say **माझ्या टोमॅटोच्या पानांवर पिवळे डाग पडत आहेत. काय करू?**, then tap again to stop. Compare the editable transcript with what you said before changing it. Record whether **टोमॅटो**, **पिवळे डाग** and the intent were preserved. Correct any errors and press **पाठवा**.
4. Wait for the automatic spoken reply. Listen for clear Marathi words and natural pacing. Ask **जुन्या पानांवर आहेत.** and check whether the reply still refers to tomato. Replay the answer and press **आवाज थांबवा** mid-sentence. Replay once more and start recording while the audio is playing. Confirm that playback stops before recording and that the new transcript captures you.
5. Repeat one recording and playback check in Default mode on the same browser. Record any browser recognition failure and verify the typed question still works. Repeat in the other presentation browser if you plan to use it.
6. Note the browser, microphone, ambient noise, any transcript corrections, mispronounced words and whether greeting, automatic reply, replay and Stop worked. Have a Marathi speaker judge pronunciation on the device.

## Additional spoken prompts

| Language | First turn | Follow-up |
| --- | --- | --- |
| Hindi | मेरे टमाटर के पत्तों पर पीले धब्बे हैं। मैं क्या करूँ? | पुराने पत्तों पर हैं। |
| English | My tomato leaves have yellow spots. What should I do? | Mostly on the older leaves. |
