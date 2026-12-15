"""Interface-objeto: cofre de banco antigo — porta redonda de latão,
gavetas de fichas por conta e fita de somadora com os lançamentos."""

PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ARA 630 — Ponte Bancária</title>
<style>
*{box-sizing:border-box}body{margin:0;font-family:Georgia,'Times New Roman',serif;
background:repeating-linear-gradient(90deg,#3a2415 0 90px,#33200f 90px 94px),
#3a2415;color:#f3e9d2;min-height:100vh}
header{text-align:center;padding:20px 10px 4px}
h1{margin:0;font-size:34px;letter-spacing:3px;text-transform:uppercase;
color:#e8cf9a;text-shadow:0 2px 0 #1c1006}
.sub{font-style:italic;color:#c9ab7c;margin:4px 0 0}
.balcao{max-width:1080px;margin:14px auto 0;padding:0 14px;display:grid;
grid-template-columns:300px 1fr 320px;gap:18px;align-items:start}
@media(max-width:900px){.balcao{grid-template-columns:1fr}}
/* porta do cofre */
.cofre{text-align:center}
.porta{width:270px;height:270px;margin:6px auto;border-radius:50%;
background:radial-gradient(circle at 38% 34%,#8a6a35,#5d451f 62%,#3d2c12);
border:10px solid #b08d4f;box-shadow:inset 0 0 0 6px #2e1d12,
inset 0 0 44px #000c,0 14px 28px #000a;position:relative;cursor:pointer}
.porta::before{content:"";position:absolute;inset:26px;border-radius:50%;
border:3px dashed #e8cf9a88}
.roda{position:absolute;left:50%;top:50%;width:118px;height:118px;
transform:translate(-50%,-50%);transition:transform 1.1s cubic-bezier(.2,.8,.3,1)}
.roda i{position:absolute;left:50%;top:50%;width:112px;height:10px;
background:linear-gradient(#e8cf9a,#8a6a35);border-radius:6px;
transform:translate(-50%,-50%)}
.roda i:nth-child(2){transform:translate(-50%,-50%) rotate(60deg)}
.roda i:nth-child(3){transform:translate(-50%,-50%) rotate(120deg)}
.miolho{position:absolute;left:50%;top:50%;width:44px;height:44px;
transform:translate(-50%,-50%);border-radius:50%;
background:radial-gradient(circle at 36% 32%,#f0dcae,#b08d4f 70%);
border:3px solid #5d451f;z-index:2}
.placa{display:inline-block;background:linear-gradient(#c9a35f,#96702f);
color:#2e1d12;border:2px solid #5d451f;border-radius:4px;padding:6px 14px;
font-variant:small-caps;letter-spacing:1px;box-shadow:0 3px 8px #0008}
.placa b{font-size:19px}
.dica{color:#c9ab7c;font-style:italic;font-size:13px}
/* gavetas de fichas */
.gaveteiro{background:linear-gradient(#4a2f18,#38220f);border:4px solid #241608;
border-radius:8px;padding:14px;box-shadow:inset 0 0 30px #0007,0 12px 24px #0009}
.gaveteiro h2{margin:0 0 10px;font-size:18px;letter-spacing:2px;
text-transform:uppercase;color:#e8cf9a;text-align:center}
.gaveta{background:linear-gradient(#5d3b1e,#4a2c14);border:2px solid #241608;
border-radius:5px;padding:10px 12px;margin-bottom:10px;cursor:pointer;
box-shadow:inset 0 1px 0 #ffffff22}
.gaveta:hover{filter:brightness(1.12)}
.gaveta.aberta{background:linear-gradient(#6e4823,#54341a);
outline:2px solid #b08d4f}
.puxador{width:74px;height:14px;margin:0 auto 8px;border:3px solid #b08d4f;
border-top:0;border-radius:0 0 14px 14px}
.etiqueta{background:#f3e9d2;color:#2e1d12;border:1px solid #b08d4f;
border-radius:3px;padding:5px 9px;text-align:center;font-variant:small-caps}
.etiqueta b{display:block;font-size:17px}
.etiqueta span{font-size:13px;color:#6a5138}
.resumo{font-size:14px;color:#e8d9b8;line-height:1.55}
.resumo b{color:#f0dcae}
/* fita de somadora */
.somadora{background:linear-gradient(#2f4f3e,#22392c);border:4px solid #16241b;
border-radius:12px;padding:14px 14px 18px;box-shadow:0 12px 24px #0009}
.somadora h2{margin:0 0 4px;font-size:17px;letter-spacing:2px;
text-transform:uppercase;color:#e8cf9a;text-align:center}
.visor{background:#1c1006;color:#ffd98a;font-family:'Courier New',monospace;
text-align:center;font-size:21px;padding:7px;border:3px inset #b08d4f;
border-radius:5px;margin-bottom:10px}
.fita{background:#f7efda;color:#33302a;font-family:'Courier New',monospace;
font-size:12.5px;padding:16px 14px 20px;position:relative;
clip-path:polygon(0 0,100% 0,100% calc(100% - 9px),96% 100%,92% calc(100% - 9px),
88% 100%,84% calc(100% - 9px),80% 100%,76% calc(100% - 9px),72% 100%,
68% calc(100% - 9px),64% 100%,60% calc(100% - 9px),56% 100%,52% calc(100% - 9px),
48% 100%,44% calc(100% - 9px),40% 100%,36% calc(100% - 9px),32% 100%,
28% calc(100% - 9px),24% 100%,20% calc(100% - 9px),16% 100%,12% calc(100% - 9px),
8% 100%,4% calc(100% - 9px),0 100%)}
.fita .cab{text-align:center;border-bottom:1px dashed #999;padding-bottom:7px;
margin-bottom:7px;letter-spacing:1px}
.linha{display:flex;justify-content:space-between;gap:8px;padding:2.5px 0}
.linha .desc{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.pos{color:#1e6b4f}.neg{color:#9c3a2b}
.total{border-top:2px solid #33302a;margin-top:8px;padding-top:7px;
font-weight:bold;display:flex;justify-content:space-between}
.carimbo{display:inline-block;border:3px double #9c3a2b;color:#9c3a2b;
padding:2px 10px;transform:rotate(-4deg);font-weight:bold;letter-spacing:2px;
margin-top:10px}
/* formulário */
main{max-width:1080px;margin:18px auto 0;padding:0 14px 38px}
.ficha{background:#f3e9d2;color:#2e1d12;border:3px solid #b08d4f;border-radius:6px;
padding:16px 18px;box-shadow:6px 6px 0 #0007}
.ficha h2{margin-top:0;font-variant:small-caps;letter-spacing:1px}
textarea{width:100%;min-height:120px;font-family:'Courier New',monospace;
font-size:12px;border:2px solid #8a6a35;border-radius:4px;background:#fffdf4;
padding:8px;color:#2e1d12}
button{background:linear-gradient(#c9a35f,#96702f);color:#2e1d12;border:2px solid #5d451f;
border-radius:5px;padding:9px 18px;font:inherit;font-variant:small-caps;
letter-spacing:1px;cursor:pointer}button:hover{filter:brightness(1.1)}
.nota{font-size:13.5px;color:#6a5138;font-style:italic}
</style></head><body>
<header><h1>Ponte Bancária</h1>
<p class="sub">ARA 630 · extratos e saldos de vários bancos num cofre só —
127.0.0.1:6300, nada sai da máquina</p></header>

<section class="balcao">
<div class="cofre">
 <div class="porta" id="porta" title="Girar a roda do cofre" role="button"
      aria-label="Girar a roda do cofre">
  <div class="roda" id="roda"><i></i><i></i><i></i></div>
  <div class="miolho"></div>
 </div>
 <p><span class="placa">saldo consolidado<br><b id="consolidado">…</b></span></p>
 <p class="dica">gire a roda do cofre e abra uma gaveta para filtrar a fita</p>
</div>

<div class="gaveteiro"><h2>Gavetas de contas</h2>
 <div id="gavetas"></div>
 <p class="resumo" id="resumo">carregando as fichas…</p>
</div>

<div class="somadora"><h2>Somadora do balcão</h2>
 <div class="visor" id="visor">R$ 0,00</div>
 <div class="fita"><div class="cab">*** FITA DE LANÇAMENTOS ***<br>
 <span id="fita-conta">todas as contas</span></div>
 <div id="fita"></div>
 <div class="total"><span>TOTAL DO PERÍODO</span><span id="fita-total">…</span></div>
 <span class="carimbo">CONFERIDO</span></div>
</div>
</section>

<main><section class="ficha"><h2>Depositar outro extrato</h2>
<p class="nota">Cole um extrato OFX, CSV ou JSON exportado do seu banco:
ele é lido e somado aqui mesmo, sem sair da máquina. A integração Open
Finance deste agente é só simulada/local (comando <code>open-finance</code>
no terminal, credencial mascarada) — nenhuma conexão real é feita.
Isto organiza extratos; não é recomendação de investimento nem
substitui contador ou consultor financeiro.</p>
<textarea id="extrato" aria-label="Extrato OFX, CSV ou JSON"></textarea>
<p><button id="analisar">Guardar no cofre</button></p>
<div id="resultado"></div></section></main>

<script>
let dados=null,filtro=null,giros=0;
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const brl=c=>(c<0?'-':'')+'R$ '+(Math.abs(c)/100).toLocaleString('pt-BR',
 {minimumFractionDigits:2,maximumFractionDigits:2});
function desenharFita(){
 const lista=dados.lancamentos.filter(l=>!filtro||l.conta===filtro);
 document.getElementById('fita-conta').textContent=filtro||'todas as contas';
 document.getElementById('fita').innerHTML=lista.map(l=>
  '<div class="linha"><span class="desc">'+l.data.slice(8,10)+'/'+l.data.slice(5,7)+
  ' '+esc(l.descricao)+'</span><span class="'+(l.valor_centavos>=0?'pos':'neg')+'">'+
  brl(l.valor_centavos)+'</span></div>').join('')||'<p>(gaveta vazia)</p>';
 const total=lista.reduce((s,l)=>s+l.valor_centavos,0);
 document.getElementById('fita-total').textContent=brl(total);
 document.getElementById('visor').textContent=brl(total);
}
function mostrar(d){
 dados=d;filtro=null;
 document.getElementById('consolidado').textContent=d.saldo_consolidado;
 document.getElementById('gavetas').innerHTML=d.contas.map(c=>
  '<div class="gaveta" data-conta="'+esc(c.conta)+'"><div class="puxador"></div>'+
  '<div class="etiqueta"><b>'+esc(c.conta)+'</b><span>'+c.lancamentos+
  ' lançamentos · saldo '+esc(c.saldo_final)+'</span></div></div>').join('');
 document.querySelectorAll('.gaveta').forEach(g=>g.onclick=()=>{
  const mesma=filtro===g.dataset.conta;
  filtro=mesma?null:g.dataset.conta;
  document.querySelectorAll('.gaveta').forEach(x=>
   x.classList.toggle('aberta',x.dataset.conta===filtro));
  desenharFita();
 });
 document.getElementById('resumo').innerHTML=
  '<b>'+d.total_lancamentos+' lançamentos</b> em '+d.total_contas+' contas · '+
  d.duplicados_removidos+' duplicado removido<br>entradas '+brl(d.entradas_centavos)+
  ' · saídas '+brl(d.saidas_centavos)+'<br>maior categoria: '+
  (d.por_categoria[0]?esc(d.por_categoria[0].categoria)+' '+
   esc(d.por_categoria[0].total):'—')+'<br><i>simulação local com dados fictícios</i>';
 desenharFita();
}
document.getElementById('porta').onclick=()=>{
 giros+=137;
 document.getElementById('roda').style.transform=
  'translate(-50%,-50%) rotate('+giros+'deg)';
};
fetch('/api/demo').then(r=>r.json()).then(mostrar);
document.getElementById('analisar').onclick=async()=>{
 const r=await fetch('/api/analisar',{method:'POST',
  headers:{'Content-Type':'application/json'},
  body:JSON.stringify({texto:document.getElementById('extrato').value})});
 const d=await r.json();
 document.getElementById('resultado').innerHTML=d.erro?
  '<p>⚠️ '+esc(d.erro)+'</p>':'<p>✅ '+d.total_lancamentos+
  ' lançamento(s) guardado(s) no cofre; saldo do período '+
  brl(d.liquido_periodo_centavos)+'.</p>';
 if(!d.erro) mostrar(d);
};
</script></body></html>
"""
