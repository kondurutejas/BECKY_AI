# BECKY | Project phases

**GitHub description:** A personal AI companion for Mac and iPhone with local Ollama models, voice shortcuts, read-only file tools, and an animated companion screen.

Your Mac runs the models and holds the conversation. Your iPhone dictates through Apple Shortcuts, sends the text to your Mac through Tailscale Serve, and speaks the reply. Both devices can display the companion page. Only allow trusted devices and users through the tailnet access policy: they share one conversation and access to the configured file tools.

1. **Terminal chat — working.** Run a conversation with Ollama on the Mac. Search and read files within the folders listed in becky/config.py. Review those folders before starting the service.
2. **Private device connection — working on the owner's devices.** Start the localhost server and Tailscale Serve as described in the README. On iPhone, connect Tailscale and visit the Serve address followed by /ping. Expect status ok.
3. **iPhone voice and Action Button — tested on device.** Create a shortcut called Hey Becky with Dictate Text, Get Contents of URL and Speak Text. POST to your own Serve address followed by /chat. Use a JSON text field named message with the Dictated Text variable. Speak the request result. Choose Hey Becky in Settings → Action Button → Shortcut, then press and hold to ask a question. The shortcut is configured on the device.
3b. **Mac wake phrase — partially verified.** The shortcut speaks when run manually. Set up “Hey Becky” in System Settings → Accessibility → Vocal Shortcuts and select the shortcut. The phrase was recognized on the owner's Mac. Confirm that saying the phrase starts dictation and returns a spoken answer. A follow-up conversation loop that stops on silence or “thanks Becky” is planned.
4. **Other AI agents — planned.** Start with a single Claude handoff. Preview what will be sent, request approval, and return the result to the conversation.
5. **Animation and polish — first screen included.** Open the server's root URL in a browser on either device. It displays Ready, Thinking, or a connection error while the page is open. Test by watching the Mac screen while asking a question on iPhone. Listening and speaking indicators need signals from the Shortcut; those, faster responses, voice improvements, and file indexing remain planned.

## Publishing through GitHub Desktop

Add this BECKY folder as a local repository. Review the Changes tab, enter BECKY as the first commit summary, and commit to main. Click Publish repository, use BECKY for the name and the description above, select your preferred visibility, then publish.
