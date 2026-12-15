import { cpSync, readFileSync, writeFileSync, existsSync, readdirSync } from 'node:fs';
import { join, relative, dirname, resolve } from 'node:path';
const origin = 'https://civilday.korayoner.dev';
const output = 'dist';
const base = resolve('release');
cpSync(base, output, {recursive:true});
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
  html=html.replace('</title>', '</title>\n'+meta.join('\n'));
  html=html.replaceAll('href="index.html"', 'href="/"').replaceAll('href="../index.html"', 'href="/"');
  writeFileSync(join(output,name),html);
}
cpSync('docs/overview.jpg',join(output,'overview.jpg'));
writeFileSync(join(output,'favicon.svg'),'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><circle cx="16" cy="16" r="15" fill="#2858bd"/><path stroke="white" stroke-width="3" fill="none" d="M16 5v11l8 4"/></svg>');
writeFileSync(join(output,'robots.txt'),'User-agent: *\nAllow: /\nSitemap: '+origin+'/sitemap.xml\n');
writeFileSync(join(output,'sitemap.xml'),'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+paths.map(p=>'  <url><loc>'+origin+p+'</loc></url>').join('\n')+'\n</urlset>\n');
console.log('Published pages:',pages.length);


// Vercel does not expose directory listings for the data links in the notes.
const folders = {history:'Rule revisions', lab:'Sampling laboratory', physical:'Physical measures', tables:'Atlas tables', weather:'Weather observations'};
for (const [dir,label] of Object.entries(folders)) {
  const rows = readdirSync(join(base,dir),{withFileTypes:true})
    .filter(item=>item.isFile()).map(item=>item.name).sort()
    .map(file=>`<li><a href="/${dir}/${encodeURIComponent(file)}" download>${file}</a></li>`).join('\n');
  writeFileSync(join(output,dir+'-files.html'),`<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>${label} files · Civil Day Atlas</title><meta name="robots" content="noindex">
<link rel="icon" href="/favicon.svg"><style>:root{color-scheme:light dark}body{font:1rem/1.7 system-ui;max-width:46rem;margin:5vh auto;padding:1rem}a{color:light-dark(#2858bd,#9eb8ff)}li{padding:.35rem;border-bottom:1px solid #80808055;overflow-wrap:anywhere}</style>
<main><a href="/">Civil Day Atlas</a> / <a href="/Resources.html">Resources</a><h1>${label}</h1><p>Download individual data files from edition 1.2.0.</p><ul>${rows}</ul></main></html>`);
}
