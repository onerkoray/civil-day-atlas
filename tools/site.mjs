import {AUTHOR, FAMILY, regions, faviconSvg} from './kit/kit.mjs';
const project = FAMILY.find(p=>p.id==='civilday');
const doi = '10.5281/zenodo.25235365';
const orcid = 'https://orcid.org/0009-0005-8730-3577';
const zenodo = 'https://doi.org/'+doi;
const source = 'https://github.com/'+project.repo;
const {brand,foot} = regions({...project, brand_href:'/', tagline:project.line, lang:'en',
  title:project.name, description:project.detail,
  note:`<a href="${zenodo}">Cite 1.2.0</a> · <a href="${orcid}">ORCID</a> · <a href="https://research.korayoner.dev/#zenodo-${doi.split('.').at(-1)}">Research record</a> · <a href="https://oss.korayoner.dev/#${project.id}">OSS profile</a> · <a href="/Resources.html#rights">Rights and credits</a>`});
const barLinks = `<a href="https://oss.korayoner.dev/">All projects</a><a href="${source}">GitHub</a>`;
const meta = `<meta name="author" content="Koray Öner"><script type="application/ld+json">${JSON.stringify({"@context":"https://schema.org","@type":"WebPage",author:AUTHOR})}</script>`;
const style = `<style>
.kd-foot {margin:36px auto 0;max-width:1240px;border-top:1px solid var(--kd-line);font-family:Inter,system-ui,sans-serif}
.kd-foot .kd-grow {flex-basis:300px}
.cda-bar {display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px;min-height:56px;padding:8px 4%;border-bottom:1px solid var(--kd-line);font:13px Inter,system-ui,sans-serif}
.cda-bar a {color:var(--kd-muted);text-decoration:none}
.cda-bar .kd-brand {color:var(--kd-text);margin-right:auto}
.cda-bar a:hover,.kd-foot a:hover {text-decoration:underline}
.kd-family nav {margin:0;min-height:0}
.cda-nav #switcher>div a {display:block}
header .top .logo {display:flex;align-items:center}
@media(max-width:1120px){header .top .logo small{display:none}header .top nav{gap:12px}}
@media(max-width:950px){header .top nav>a.secondary{display:none}}
@media(max-width:640px){.cda-bar .kd-brand{flex-basis:100%}}
:root:not([data-theme]){--kd-text:#111318;--kd-muted:#5e6470;--kd-line:#e2e4e9;--kd-raise:#fff}
@media(prefers-color-scheme:dark){:root:not([data-theme]){--kd-text:#e6e8eb;--kd-muted:#a8adb5;--kd-line:#262a32;--kd-raise:#191c23}}
</style>`;
function shell(html) {
  const interactive=html.includes('id="switcher"');
  html=html.replace('<title>',meta+'<title>').replace('</style>', '</style>'+style)
    .replace('<style>', '<style>'+kitCss+'\n');
  if(interactive) {
    html=html.replace(/<a class="logo"[^>]*>.*?<\/a>/s,brand.replace('brand kd-brand','logo kd-brand'))
      .replace('<details id="switcher">',`<a class="secondary" href="${source}">GitHub</a><details id="switcher">`)
      .replace('</div></details><button id="theme"',barLinks+'</div></details><button id="theme"')
      .replace(/<footer class="wrap kd-foot">.*?<\/footer>/s,foot.replace('<details class="kd-family">','<a href="#start">Back to top ↑</a><details class="kd-family">'));
  } else {
    const header=`<header class="cda-bar">${brand}${barLinks}</header>`;
    if (!html.includes('</main>')) {
      html=html.replace('<header>',header+'<header>').replace('</html>',foot+'</html>');
    } else html=html.replace(/<nav><a href="(?:\.\.\/index.html|\/)">Civil Day Atlas<\/a>/, '<nav>')
      .replace(/<(nav|main)>/,header+'<$1>').replace('</main>', '</main>'+foot);
  }
  if(!html.includes('kd-brand\"')||!html.includes('kd-directory'))throw Error('Missing site kit region');
  return html;
}
import { cpSync, readFileSync, writeFileSync, existsSync, readdirSync } from 'node:fs';
import { join, relative, dirname, resolve } from 'node:path';
const origin = project.url.slice(0,-1);
const output = 'dist';
const base = resolve('release');
cpSync(base, output, {recursive:true});
const kitCss = readFileSync('tools/kit/kit.css','utf8').replaceAll('url(fonts/', 'url(/fonts/');
const pages = readdirSync(base,{recursive:true}).filter(p=>p.endsWith('.html')).sort();
const paths = [];
for (const name of pages) {
  const route = name === 'index.html' ? '/' : '/' + name.replaceAll('\\','/');
  paths.push(route);
  const file = join(base,name);
  let html = readFileSync(file,'utf8');
  // Keep parent references separate from similarly named release directories.
  html = html.replace(/href="(\.\.\/[^"]+)"/g, (match, href) => {
    const target = resolve(dirname(file),href.split(/[?#]/)[0]);
    if (!relative(base,target).startsWith('..')) return match;
    const path = relative('.',target).replaceAll('\\','/');
    if (path.startsWith('..') || !existsSync(target)) throw Error(href);
    if (path === 'history') return 'href="https://github.com/onerkoray/civil-day-atlas/tree/main/history"';
    cpSync(target,join(output,'source',path));
    return 'href="/source/'+path+'"';
  });
  html = html.replace("default-src 'none'; style-src", "default-src 'none'; img-src 'self'; style-src");
  html = html.replace(/href="\.\.\/(history|lab|physical|tables|weather)\/"/g, 'href="/$1-files.html"');
  const title = html.match(/<title>(.*?)<\/title>/i)[1];
  const meta = [
    '<link rel="canonical" href="'+origin+route+'">',
    '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
    '<meta property="og:title" content="'+title.replaceAll('"','&quot;')+'">',
    '<meta property="og:url" content="'+origin+route+'">',
    '<meta property="og:image" content="'+origin+'/overview.jpg">',
    '<meta property="og:type" content="website">',
    '<meta name="twitter:card" content="summary_large_image">'
  ];
  if(route==='/') meta.push('<meta name="description" content="Explore 6,381,648 local dates in 312 time zones. Nine reproducible studies show how clock changes and time zone revisions affect daily statistics.">');
  if(route==='/') meta.push(`<meta name="citation_title" content="Civil Day Atlas. Local date duration, sampling coverage and historical revisions"><meta name="citation_author" content="Öner, Koray"><meta name="citation_doi" content="${doi}"><meta name="citation_publication_date" content="2026/12/15">`);
  html=html.replace('</title>', '</title>\n'+meta.join('\n'));
  html=html.replaceAll('href="index.html"', 'href="/"').replaceAll('href="../index.html"', 'href="/"');
  writeFileSync(join(output,name),shell(html));
}
cpSync('docs/overview.jpg',join(output,'overview.jpg'));
writeFileSync(join(output,'favicon.svg'),faviconSvg(project));
writeFileSync(join(output,'robots.txt'),'User-agent: *\nAllow: /\nSitemap: '+origin+'/sitemap.xml\n');
writeFileSync(join(output,'sitemap.xml'),'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+paths.map(p=>'  <url><loc>'+origin+p+'</loc></url>').join('\n')+'\n</urlset>\n');
console.log('Published pages:',pages.length);


// Vercel does not expose directory listings for the data links in the notes.
const folders = {history:'Rule revisions', lab:'Sampling laboratory', physical:'Physical measures', tables:'Atlas tables', weather:'Weather observations'};
for (const [dir,label] of Object.entries(folders)) {
  const rows = readdirSync(join(base,dir),{withFileTypes:true})
    .filter(item=>item.isFile()).map(item=>item.name).sort()
    .map(file=>`<li><a href="/${dir}/${encodeURIComponent(file)}" download>${file}</a></li>`).join('\n');
  writeFileSync(join(output,dir+'-files.html'),shell(`<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>${label} files · Civil Day Atlas</title><meta name="robots" content="noindex">
<link rel="icon" href="/favicon.svg"><style>:root{color-scheme:light dark}body{font:1rem/1.7 system-ui;max-width:46rem;margin:5vh auto;padding:1rem}a{color:light-dark(#2858bd,#9eb8ff)}li{padding:.35rem;border-bottom:1px solid #80808055;overflow-wrap:anywhere}</style>
<main><a href="/">Civil Day Atlas</a> / <a href="/Resources.html">Resources</a><h1>${label}</h1><p>Download individual data files from edition 1.2.0.</p><ul>${rows}</ul></main></html>`));
}
