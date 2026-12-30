export function createStatus(el){
  let lastState='';
  return function display(info,component,inspector){
    const {state,enabled,remaining}=info;
    const clipped=state==='active'&&!!info.detail?.clipped;
    const key=[state,enabled,remaining,info.modified,component,clipped].join('/');
    if(lastState===key)return;
    lastState=key;
    for(const [id,on] of [['worldPre',!enabled],['worldNew',enabled]]){
      const button=el(id);
      button.setAttribute('aria-pressed',String(on));button.disabled=state==='preview'
    }
    const label={off:'GI fixa',baked:'Híbrida pronta · bake',preview:enabled?'Prévia direta':'GI fixa · a editar',
      pending:'A calcular GI…',active:clipped?'GI parcial · fora do volume':'GI híbrida ativa',partial:'GI indisponível · prévia'}[state];
    const count=remaining&&state!=='pending'&&state!=='preview'?
      (component==='total'?' · '+remaining+(remaining===1?' sonda':' sondas'):' · sondas em pausa'):'';
    const output=el('worldState');
    output.textContent=label+count;output.setAttribute('data-gi',state);
    inspector?.showGI(enabled,state,label+count)
  }
}
