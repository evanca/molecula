import {initializeApp,getApps} from 'firebase/app';
import {getAI,AgentPlatformBackend,getGenerativeModel,InferenceMode,InferenceSource} from 'firebase/ai';
import {instrument} from './instrument.js';
document.getElementById('run').onclick=async()=>{
  const job=window.studyJob,result={startedAt:new Date().toISOString(),overflows:0,mode:'ONLY_ON_DEVICE'};
  const start=performance.now();let restore;
  try {
    result.availability=await LanguageModel.availability(job.options);
    if(result.availability!=='available')throw Error('Cached model unavailable; no download permitted');
    restore=instrument(result);
    const app=getApps()[0]??initializeApp(job.publicConfig);
    const ai=getAI(app,{backend:new AgentPlatformBackend('global')});
    const model=getGenerativeModel(ai,{mode:InferenceMode.ONLY_ON_DEVICE,
      onDeviceParams:{createOptions:job.options,promptOptions:{signal:AbortSignal.timeout(180000)}}});
    const parts=job.parts.map(p=>p.type==='text'?{text:p.value}:{inlineData:{mimeType:p.mime,data:p.base64}});
    const {response}=await model.generateContent(parts);
    result.inferenceSource=response.inferenceSource;
    result.answer=response.text();
    if(response.inferenceSource!==InferenceSource.ON_DEVICE)throw Error('Expected ON_DEVICE');
  } catch(error){result.error={name:error.name,message:error.message};}
  finally{restore?.();result.durationMs=Math.round(performance.now()-start);window.studyResult=result;document.getElementById('status').textContent=result.error?result.error.message:'Completed';}
};
