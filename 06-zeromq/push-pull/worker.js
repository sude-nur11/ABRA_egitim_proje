const zeromq = require('zeromq');

const socket = new zeromq.Pull(); //pull soket türü

runWorker();

async function runWorker() {
    await socket.connect('tcp://127.0.0.1:9000');
    console.log('producera baglanildi');

    for await (const [msg] of socket) {
        console.log('Gelen mesaj:', msg.toString());
    }
}