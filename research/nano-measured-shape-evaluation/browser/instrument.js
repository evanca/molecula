// Observe real Firebase-created sessions without changing inputs or generation.
const sha=async bytes=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),b=>b.toString(16).padStart(2,'0')).join('');
export function instrument(result) {
  const native=LanguageModel.create.bind(LanguageModel),sessions=[];
  const original=Object.getOwnPropertyDescriptor(LanguageModel,'create');
  Object.defineProperty(LanguageModel,'create',{configurable:true,value:async options=>{
    const session=await native(options);sessions.push(session);
    result.nativeCreateCalls=(result.nativeCreateCalls??0)+1;
    result.actualCreateOptions={expectedInputs:options.expectedInputs,expectedOutputs:options.expectedOutputs,temperature:options.temperature,topK:options.topK};
    result.temperature=session.temperature??null;result.topK=session.topK??null;
    result.contextBefore={used:session.contextUsage,window:session.contextWindow};
    session.addEventListener('contextoverflow',()=>result.overflows++);
    return new Proxy(session,{get(target,key){
      if(key==='prompt')return async(messages,options)=>{
        result.nativePromptCalls=(result.nativePromptCalls??0)+1;
        result.nativeInput=[];
        for(const message of messages){
          const parts=[];
          for(const part of message.content){
            if(part.type==='text'){parts.push({type:'text',value:part.value});continue;}
            const bitmap=part.value,canvas=new OffscreenCanvas(bitmap.width,bitmap.height);
            const ctx=canvas.getContext('2d',{willReadFrequently:true,colorSpace:'srgb'});ctx.drawImage(bitmap,0,0);
            parts.push({type:'image',width:bitmap.width,height:bitmap.height,rgbaSha256:await sha(ctx.getImageData(0,0,bitmap.width,bitmap.height).data)});
          }
          result.nativeInput.push({role:message.role,parts});
        }
        result.measuredInputUsage=typeof target.measureContextUsage==='function'?await target.measureContextUsage(messages):null;
        const start=performance.now();
        try{return await target.prompt(messages,options);}
        finally{result.promptDurationMs=Math.round(performance.now()-start);result.contextAfter={used:target.contextUsage,window:target.contextWindow};}
      };
      const value=Reflect.get(target,key,target);return typeof value==='function'?value.bind(target):value;
    }});
  }});
  return ()=>{for(const session of sessions)session.destroy();Object.defineProperty(LanguageModel,'create',original);result.nativeSessionsDestroyed=sessions.length;};
}
