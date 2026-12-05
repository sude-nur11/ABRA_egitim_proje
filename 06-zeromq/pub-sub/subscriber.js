const zeromq = require("zeromq");

//soket türü
const socket = new zeromq.Subscriber();

const channelName = process.argv[2] || "topic1";

runSubscriber();

async function runSubscriber() {
  await socket.connect("tcp://127.0.0.1:9000");
  console.log("# subscriber baglandi")
  await socket.subscribe(channelName);
  console.log(`# subscriber ${channelName} kanalina abone olundu`)
  
  for await (const [topic, msg] of socket) {
    console.log(`# Topic: ${topic.toString()}, Message: ${msg.toString()}`);
  }
}