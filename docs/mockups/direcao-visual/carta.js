// elo, nota, claro, metal, escuro, esmalte, ...
const E=[["Ferro",14,"#a8a59d","#625f59","#1b1a19","#4a4845","Tavrin","TOP","Porto Velho","PV","BR","CBLOL"],["Bronze",26,"#d6a084","#8a5a42","#22110b","#6d3521","Nilsen","SUP","Nordlys","NL","DK","LEC"],["Prata",37,"#dbe3e8","#8b99a2","#182026","#526b7c","Marek","ADC","Wisla Five","WF","PL","LEC"],["Ouro",45,"#eedaa6","#b3925a","#241808","#8f6a22","Rivaux","MID","Cercle Nord","CN","FR","LEC"],["Platina",56,"#b9dfdb","#6d9a98","#0c2221","#1d7f7a","Haneul","JNG","Busan Wave","BW","KR","LCK"],["Esmeralda",67,"#a9dcc3","#4e8a70","#061f16","#0b8a5c","Lindqvist","TOP","Norrsken","NK","SE","LEC"],["Mestre",78,"#d9c3ec","#7d5f9c","#180b26","#7d32c4","Corvo","ADC","Rio Norte","RN","BR","CBLOL"],["Grão-Mestre",87,"#eebab0","#99504c","#240709","#bd2226","Weilong","MID","Jade River","JR","CN","LPL"],["Desafiante",95,"#f3e6bd","#c0a062","#0b1f2f","#1fa6d0","Seojin","JNG","Seoul Crown","SC","KR","LCK"]];
const POS={TOP:"Topo",JNG:"Selva",MID:"Meio",ADC:"Atirador",SUP:"Suporte"};
// Ícones de rota: chapados, uma cor só, iguais em todos os elos. [forma, parte apagada]
const IC={
TOP:["M4 4H43L34 13H13V34L4 43Z","M44 20V44H20L27 37H37V27ZM19 19H29V29H19Z"],
ADC:["M44 44H5L14 35H35V14L44 5Z","M4 28V4H28L21 11H11V21ZM19 19H29V29H19Z"],
MID:["M4 44V34L34 4H44V14L14 44Z","M4 25V4H25L18 11H11V18ZM44 23V44H23L30 37H37V30Z"],
JNG:["M6 1C17 8 23 18 24 29 25 18 31 8 42 1 33 14 27 31 24 47 21 31 15 14 6 1ZM1 16C10 20 18 30 19 43 10 36 4 27 1 16ZM47 16C38 20 30 30 29 43 38 36 44 27 47 16ZM24 4 28.200 12 24 21 19.800 12Z",""],
SUP:["M17.500 3H30.500L32.500 7 24 16.500 15.500 7ZM0 11H15.500L20.500 16.500 17 28 9 24.500 13 18.500H11C6 18.500 2 14.500 0 11ZM48 11H32.500L27.500 16.500 31 28 39 24.500 35 18.500H37C42 18.500 46 14.500 48 11ZM24 20.500 26.200 22.500 30.500 40.500 24 46 17.500 40.500 21.800 22.500Z",""]};
const f=(d,c)=>`<path d="${d}" fill="${c}"/>`,cruz=(a,b)=>f("M0 0H30V20H0Z",a)+f("M9 0H13V8H30V12H13V20H9V12H0V8H9Z",b);
const B={DE:f("M0 0H30V7H0Z","#111")+f("M0 6.700H30V13.400H0Z","#d00")+f("M0 13.300H30V20H0Z","#ffce00"),BR:f("M0 0H30V20H0Z","#169b48")+f("M15 2 27 10 15 18 3 10Z","#fedd00")+'<circle cx="15" cy="10" r="4" fill="#1b2a7a"/>',DK:cruz("#c8102e","#fff"),SE:cruz("#006aa7","#fecc02"),PL:f("M0 0H30V10H0Z","#fff")+f("M0 10H30V20H0Z","#dc143c"),FR:f("M0 0H10V20H0Z","#1c3f94")+f("M10 0H20V20H10Z","#fff")+f("M20 0H30V20H20Z","#ed2939"),CN:f("M0 0H30V20H0Z","#de2910")+f("M7 3 8.2 6.5H12L9 8.8 10.1 12.3 7 10.2 3.9 12.3 5 8.8 2 6.5H5.8Z","#ffde00"),KR:f("M0 0H30V20H0Z","#fff")+f("M10 10A5 5 0 0 1 20 10Z","#cd2e3a")+f("M10 10A5 5 0 0 0 20 10Z","#0047a0")+f("M4 4 7 2 8 4 5 6ZM22 4 23 2 26 4 25 6ZM4 16 5 14 8 16 7 18ZM22 16 25 14 26 16 23 18Z","#222")};
// arquivo: proporção, centro do rosto (x, y), zoom
const F={faker:[.7555,.44,.27,1.2],anonimo:[.6667,.515,.262,2.35],chovy:[1,.49,.3,1.12],caps:[.86,.51,.31,1],keria:[.853,.57,.38,1.12]};
const mix=(a,b,p)=>`color-mix(in srgb,${a} ${p}%,${b})`;
// Desenhadas por bordas.cjs
const moldura=n=>`<img class="mold" src="../../../frontend/public/img/frames/${n}.webp" alt="">`;
const ic=k=>`<svg class="ic" viewBox="0 0 48 48" aria-hidden="true"><path d="${IC[k][0]}"/>${IC[k][1]?`<path class="f" d="${IC[k][1]}"/>`:""}</svg>`;

function imagem(k,v,cor){const[r,fx,fy,z,alt]=F[k],w=z*150*r,tx=v==="coluna"?62:50,ty=k==="anonimo"?36:33;
  const l=Math.min(0,Math.max(100-w,tx-fx*w)),t=Math.min(0,Math.max(100-z*100,ty-fy*z*100));
  return `<span class="imagem"><img src="../../../frontend/public/fotos/${k}.webp" alt="" style="width:${w}%;height:${z*100}%;left:${l}%;top:${t}%">${k==="anonimo"?`<i style="background:radial-gradient(ellipse 62% 46% at ${tx+4}% 44%,${cor} 40%,#05080d 115%)"></i><i style="background:linear-gradient(90deg,#0b1017 ${tx-34}%,#fff ${tx+6}%)"></i>`:""}</span>`}
const carta=(v,[nome,nota,pos,eq,liga,pais,foto,n],attr="")=>`<button class="c ${v}" ${attr} style="--l:${E[n][2]}" aria-label="${nome}, ${POS[pos]}, nota ${nota}, ${E[n][0]}, ${eq}">${imagem(foto,v,mix(E[n][5],E[n][2],62))}${moldura(n)}<span class="nota">${nota}</span>${ic(pos)}<svg class="band" viewBox="0 0 30 20" role="img" aria-label="${pais}">${B[pais]}</svg><span class="nome" style="font-size:${Math.min(12.6,112/nome.length)}cqw">${nome}</span><span class="eq">${eq}</span><span class="pe">${liga}, 2024</span></button>`;
