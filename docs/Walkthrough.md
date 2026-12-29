# Chhal AI V1.0 walkthrough

## First conversation

1. With the server running, open [Chhal AI](http://127.0.0.1:8765) in a desktop browser. Choose **Create account**. Use a test email address and a unique test password of at least eight characters. This local application does not verify email ownership.
2. On **Discover**, choose Steve Jobs, Rick Sanchez, Masashi Kishimoto or Mohandas Karamchand Gandhi and choose **New chat**. Choose Local Qwen or a Groq model. For Groq, confirm sharing the prompt and relevant sample context. Select a suggested question, edit it if you like, and press Enter or the up arrow to send. Shift+Enter inserts a new line.
3. Open **Sources** beneath a supported answer to inspect passage references. Follow up about the same topic. Then ask for an unsupported personal detail, such as a private phone number, and check that the simulation declines to invent an answer.
4. Use **+** in the conversation header to start an independent thread. Reopen the earlier conversation from **Chats**. The trash icon deletes just the selected conversation after confirmation. Chat deletion is permanent.

## Try the four samples

| Profile | Starting question | Follow-up |
| --- | --- | --- |
| Steve Jobs | Who started Apple with you? | Where did you start it? |
| Gandhi | Where were you born? | When was that? |
| Rick Sanchez | What is the green juice in your portal gun? | What happened when Morty used soda? |
| Masashi Kishimoto | When did Naruto begin serialization? | When did it end? |

For a guided exercise with two downloadable files, open [The library handover](http://127.0.0.1:8765/guide/index.html) while the app runs.

## Create a profile and improve its knowledge

1. Choose **Create profile**. Enter a display name and a unique handle. The default is **Private · Hidden**. Select **Create and add knowledge**.
2. Choose **Add source**. Select a document, paste original material, or submit a public HTTPS page. Give the source a recognizable name, record its provenance and confirm permission to use it. Choose **Add and index**. Use non-sensitive test material you are allowed to share.
3. Check readiness. Begin with at least 30 usable words and 12 distinct content words. Provide sufficient detail about the person's voice and viewpoints. A ready status alone cannot guarantee fidelity.
4. Choose **Edit profile**, then **Suggest style from knowledge**. Review the suggestion, choose **Use this style**, edit as needed, and **Save changes**.
5. Start a chat and ask a question grounded in the supplied material. Ask about an omitted detail. Return to the profile's **Knowledge** screen and add a second source documenting this detail. Ask again. Try replacing or removing the source and opening a fresh chat. Existing responses are retained.

## Two-account access check

Use a regular window and a private window to keep accounts separate. Tabs within the same browser session share sign-in cookies. Never put secrets in a profile. Even if full-text reading is disabled, answers can reveal details from the material.

1. As the owner, change visibility to **Private · Visible** and save.
2. In a separate private browser window, register a second account. Search for the handle, open the profile and choose **Request access**.
3. As owner, open **Access requests** and approve. As the second user, reopen the profile from **Discover**, start a chat and send a question.
4. As owner, open the profile under **My profiles** and select **Revoke**. As the second user, try another message. The server should refuse it. Earlier messages should remain readable. For a hidden profile the owner can directly grant access using the other registered email.
5. Set visibility to **Public** to allow every local account to chat. Individual grants alone cannot exclude users from a public profile.

## Recovery

- **Delete profile** removes it from discovery. Restore via **My profiles → Deleted profiles** within 30 days.
- To delete a test account, delete its active profiles first. Open **Account settings**, choose **Delete account**, and enter the password. Use **Restore deleted account** on the sign-in screen within 30 days. Restore individual profiles separately before their original deadlines.

## Interface checks

Run `node --test tests/ui.test.mjs` from the project root with Node 22.9 or newer. This suite checks rendering helpers and visibility logic. The practical checks above exercise the running app.
