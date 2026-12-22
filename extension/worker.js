chrome.runtime.onMessage.addListener((msg,sender,reply)=>{
  if(sender.id !== chrome.runtime.id || sender.origin !== "https://web.whatsapp.com" || !Array.isArray(msg.names)) return;
  fetch("http://127.0.0.1:48631/chats",{
    method:"POST",headers:{"Content-Type":"application/json","X-Dashboard-Key":"__LOCAL_KEY__"},
    body:JSON.stringify(msg.names),redirect:"error",credentials:"omit"
  }).then(r=>reply(r.ok)).catch(()=>reply(false));
  return true;
});
