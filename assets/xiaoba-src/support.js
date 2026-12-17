// Blend the two planted poses without modifying either animation clip. At the Walk seam
// the feet are staggered; Turn, Wave and Idle all use a gathered stance. Solve two rigid
// links in the sagittal plane to lift just one shoe at a time, with horizontal soles.
const smooth=s=>s*s*(3-2*s),clamp=v=>Math.max(0,Math.min(1,v));
const blendDuration=.44;
export function supportBlend(rig,walkingIn,t=0){
 rig.play('Walk');rig.sample(t);rig.pivot.updateMatrixWorld(true);
 const joints=rig.joints,body=rig.body,hip=joints['CTRL.HipSlide'];
 const snapshot=()=>Object.entries(joints).map(([name,j])=>({name,j,p:j.position.clone(),q:j.quaternion.clone()}));
 const walking=snapshot();const legs=['L','R'].map(side=>{
   const thigh=joints['CTRL.Thigh.'+side],shin=joints['CTRL.Shin.'+side],foot=joints['CTRL.Foot.'+side];
   const local=rig.pivot.worldToLocal(foot.getWorldPosition(foot.position.clone()));
   const a=shin.position,b=foot.position;
   return {thigh,shin,foot,z:local.z-body.position.z,y:local.y,upper:a.length(),lower:b.length(),alpha:Math.atan2(a.z,-a.y),beta:Math.atan2(b.z,-b.y)};
 });
 rig.active.stop();const standing=snapshot(),zero=body.position.y;
 const first=Math.abs(legs[0].z)>Math.abs(legs[1].z)?0:1;
 // The longer reach closes first when stopping, and opens last when setting out.
 let phase=walkingIn?0:1,enter=walkingIn;
 function apply(q){
   const u=smooth(q);
   standing.forEach(({j,p,q},i)=>{j.position.lerpVectors(p,walking[i].p,u);j.quaternion.slerpQuaternions(q,walking[i].q,u)});
   body.position.z=0;hip.position.x=-body.position.x;
   for(const [i,leg] of legs.entries()){
     const k=clamp(2*q-(i===first?1:0)),z=leg.z*smooth(k),lift=.003*Math.sin(k*Math.PI)**2;
     const drop=body.position.y+hip.position.y+leg.thigh.position.y-leg.y-lift;
     const {upper:a,lower:b,alpha,beta}=leg,d=Math.hypot(drop,z);
     const angle=Math.atan2(z,drop)+Math.acos(Math.min(1,(a*a+d*d-b*b)/(2*a*d)));
     const bend=Math.acos(Math.max(-1,Math.min(1,(d*d-a*a-b*b)/(2*a*b))));
     const tx=alpha-angle,sx=beta-angle+bend-tx;
     leg.thigh.rotation.set(tx,0,0);leg.shin.rotation.set(sx,0,0);leg.foot.rotation.set(-tx-sx,0,0);
   }
   rig.pivot.updateMatrixWorld(true);
 }
 function restore(){standing.forEach(({j,p,q})=>{j.position.copy(p);j.quaternion.copy(q)});body.position.y=zero}
 apply(phase);
 return {get entering(){return enter},get phase(){return phase},reverse(){enter=false},restore,
  advance(dt){phase=clamp(phase+(enter?1:-1)*dt/blendDuration);apply(phase);return enter?phase>=1:phase<=0}
 };
}
