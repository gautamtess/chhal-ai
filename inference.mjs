import {getLlama, LlamaChatSession} from "./runtime/node_modules/node-llama-cpp/dist/index.js";
import {createInterface} from "node:readline";
import {fileURLToPath} from "node:url";

const llama = await getLlama({gpu:false,build:"never",progressLogs:false,logLevel:"error"});
const model = await llama.loadModel({
    useMmap:false, modelPath:process.env.CHHAL_MODEL || fileURLToPath(new URL("./runtime/model.gguf",import.meta.url))
});
const context = await model.createContext({contextSize:2048,threads:2});
const seq = context.getSequence();
for await(const line of createInterface({input:process.stdin,crlfDelay:Infinity})) {
    try {
        const {system,prompt,tokens} = JSON.parse(line);
        await seq.clearHistory();
        const chat = new LlamaChatSession({contextSequence:seq,systemPrompt:system});
        const answer = await chat.prompt(prompt,{maxTokens:tokens,temperature:0,repeatPenalty:{penalty:1.08}});
        chat.dispose({disposeSequence:false});
        console.log("RESULT "+JSON.stringify({answer}));
    } catch(err) {
        console.log("RESULT "+JSON.stringify({error:err.message}));
    }
}
await llama.dispose();

