import {WorkerEntrypoint} from 'cloudflare:workers';
import {run} from './memory.mjs';
export class ProjectMemory extends WorkerEntrypoint {
 async execute(session,op,arg){return run(this.env,session,op,arg)}
}
export default {fetch(){return new Response(null,{status:404})}};
