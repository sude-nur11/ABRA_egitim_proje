const zeromq = require('zeromq'); //sabit oluşturduk

//soket türü burayı ben yapılıandırıyorum
const socket = new zeromq.Push(); //push soket türü

runProducer()

async function runProducer() {
    await socket.bind('tcp://127.0.0.1:9000') //await asenkron bir yapı altında kullanılır
    console.log('Producer veri gonderme icin hazir.');

    process.stdin.once("data", async () => {
        for (let i = 0; i < 10000; i++) {
            await socket.send('Merhaba, bu producer tarafindan gonderilmistir job (#' + i + ')'); //veri gönderme
            await new Promise(resolve => setTimeout(resolve, 1000)); //1 saniye bekletme
            setTimeout(() => {}, 1000);} //1 saniye bekletme    
    });
}
