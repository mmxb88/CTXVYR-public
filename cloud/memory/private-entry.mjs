import {WorkerEntrypoint} from 'cloudflare:workers';
import {review} from './review.mjs';
export {default} from './gateway.mjs';

// Bind only to the trusted interactive host. Do not route this through MCP.
export class ConsentReview extends WorkerEntrypoint {
 async renderOrDecide(request,context){
  const origin=this.env.CONSENT_HOST_ORIGIN;
  if(!origin)return new Response(null,{status:404});
  return review(request,this.env.AUTH,origin,context)
 }
}

import {receive} from './oauth-read.mjs';
export class OAuthMemoryRead extends WorkerEntrypoint {
 async read(request,identity){return receive(request,identity,this.env)}
}

import {readConsent,closeSession} from './read-consent.mjs';
export class ReadConsent extends WorkerEntrypoint {
 async logout(identity){return closeSession(this.env,identity)}
 async renderOrDecide(request,context){return readConsent(request,this.env,context)}
}
