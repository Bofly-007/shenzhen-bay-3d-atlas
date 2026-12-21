// Shared by the standalone viewer and the offline metric shell. Directory names
// distinguish components that share one name in the city index.
export function installBuildingSearch({rows,aliases,spec,street,host,view,select,close,closePanels,nameFor=row=>row[1]}){
  const el=id=>document.getElementById(id);
  const toggle=el('lookupToggle'),box=el('lookupBox'),input=el('lookupText');
  const list=el('lookupResults'),note=el('lookupNote'),pageSize=24;
  const normalize=s=>String(s||'').normalize('NFKC').toLowerCase().replace(/\s+/g,'');
  const collator=new Intl.Collator('zh-CN',{numeric:true});
  let index;
  function search(){
    // The directory finishes registering its views after this handler is bound.
    if(!index)index=rows.map(row=>{
      const name=nameFor(row)||row[1]||row[2];
      return {row,name,fields:[row[0],name,row[1],row[2]].map(normalize)};
    });
    const q=normalize(input.value),douyin=['抖音','douyin'].includes(q);
    const brand=douyin||['飞书','lark'].includes(q),insurance=street&&/大家财险|大家金融|大家保险/.test(q);
    const rank=fields=>fields.includes(q)?0:fields.some(s=>s.startsWith(q))?1:2;
    const buildings=[],views=[];
    for(const {row,name,fields} of index){
      const id=row[0],hq=douyin&&id==='P0007';
      if(brand){if(!hq&&!['B2094','B2920'].includes(id))continue}
      else if(insurance){if(!['B2921','B2083'].includes(id))continue}
      else if(q?!fields.some(s=>s.includes(q)):!row[1])continue;
      const label=hq?name+'（建成情景）':brand?'关联办公地点 · '+name:name;
      buildings.push({label,id,rank:hq?-1:rank(fields),choose:()=>select(row)});
    }
    for(const [label,key] of aliases){
      const title=normalize(label);
      if(spec[key]&&title.includes(q))views.push({label,rank:rank([title]),choose:()=>view(key)});
    }
    if(q){
      buildings.sort((a,b)=>a.rank-b.rank||collator.compare(a.label,b.label)||collator.compare(a.id,b.id));
      views.sort((a,b)=>a.rank-b.rank);
    }
    const groups=[['建筑与部件',buildings],['地标视角',views]];
    if(!q||views[0]?.rank<buildings[0]?.rank)groups.reverse();
    const results=groups.flatMap(([label,items])=>{
      if(items.length)items[0].heading=label+' · '+items.length;
      return items;
    });
    list.replaceChildren();list.scrollTop=0;list.dataset.resultCount=String(results.length);
    let shown=0;
    function appendResults(limit){
      const start=shown;
      let first;
      for(;shown<Math.min(limit,results.length);shown++){
        const {heading,label,id,choose}=results[shown];
        if(heading){const h=document.createElement('strong');h.className='lookup-heading';h.textContent=heading;list.append(h)}
        const button=document.createElement('button');button.type='button';button.dataset.lookupResult=id||'view';
        button.textContent=id?label+'　'+id:label;
        button.onclick=()=>{choose();close()};list.append(button);
        if(!first)first=button;
      }
      if(shown<results.length){
        const actions=document.createElement('div');actions.className='lookup-pages';
        const add=(label,key,end)=>{
          const button=document.createElement('button');button.type='button';button.dataset[key]='true';button.textContent=label;
          button.onclick=()=>{actions.remove();appendResults(end)};actions.append(button);
        };
        add('显示更多（'+shown+' / '+results.length+'）','lookupMore',shown+pageSize);
        if(results.length-shown>pageSize)add('显示全部','lookupAll',results.length);
        list.append(actions);
      }
      note.textContent=results.length?'已显示 '+shown+' / '+results.length+'，请从列表中选择。':'未找到匹配项，请换个楼名或编号。';
      if(buildings[0]?.id==='P0007'&&douyin)note.textContent+=' 抖音深圳第二总部为在建项目，展示建成方案。';
      else if(brand&&buildings.length)note.textContent+=' 关联字节跳动办公地点，未核实独立楼址。';
      if(start)first?.focus();
    }
    appendResults(pageSize);
  }
  el('lookupBar').hidden=false;
  toggle.onclick=()=>{
    if(!box.hidden){close();return}
    closePanels();box.hidden=false;toggle.setAttribute('aria-expanded','true');search();input.focus();
  };
  input.oninput=search;
  box.onkeydown=e=>{
    // Enter may belong to a Chinese IME rather than to the search box.
    if(e.isComposing||e.keyCode===229)return;
    if(e.key==='Escape'){close();toggle.focus();e.preventDefault();return}
    if(e.key==='ArrowDown'||e.key==='ArrowUp'){
      const buttons=Array.from(list.querySelectorAll('button'));
      const next=buttons.indexOf(e.target)+(e.key==='ArrowDown'?1:-1);
      if(next<0)input.focus();else if(buttons.length)buttons[Math.min(next,buttons.length-1)].focus();
      e.preventDefault();return;
    }
    if(e.key!=='Enter')return;
    if(e.repeat){e.preventDefault();return}
    if(e.target!==input)return; // Let a deliberately focused button activate normally.
    e.preventDefault();
    const first=list.querySelector('[data-lookup-result]');
    if(list.dataset.resultCount==='1')first?.click();else first?.focus();
  };
  host.addEventListener('pointerdown',close);
  el('info').addEventListener('click',close);el('layer').addEventListener('click',close);
}
