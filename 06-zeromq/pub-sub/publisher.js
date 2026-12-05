const zeromq = require("zeromq");

//soket türü
const socket = new zeromq.Publisher();

runPublisher();

async function runPublisher() {
  await socket.bind("tcp://127.0.0.1:9000");

  console.log("# publisher baglandi");
  console.log("#mesaj formati: 'kanalAdi:mesaj'");

  process.stdout.on("data", (data)=> {

    const usermessage = data.toString().replace("\n","");
    if(usermessage === 'q'){
        process.exit(0);
    };

    if(usermessage.includes(":") && usermessage.split(":").length === 2){
        const chanel_massage = usermessage.split(":");
        socket.send([chanel_massage[0],chanel_massage[1]]);
    } else {
        console.log("yanlis mesaj formati,\n mesaj gondermek icin 'kanalAdi:mesaj' formatinda yaziniz");
    }
    
    console.log("# topic1 e mesaj gonderildi");
  });
}