const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();p.on('pageerror',e=>console.log('PE',e.message));p.on('console',m=>console.log('C',m.text()));
await p.goto('http://127.0.0.1:8111/index.html');console.log(await p.evaluate('window.DONE'));await b.close();})();
