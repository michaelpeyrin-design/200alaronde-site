from pathlib import Path
import json, re, html
from urllib.parse import urlsplit

ROOT = Path(__file__).parent
SITE_URL = "https://200alaronde.fr"
SITE_NAME = "200 à la ronde"
DEFAULT_DESC = "200 à la ronde, association cycliste grenobloise dédiée aux sorties longue distance de 200 km et plus, Dodecaudax et BRM."
DEFAULT_IMAGE = "/assets/img/logo-200alaronde-round.png"
CAROUSEL_JS = """<script>document.addEventListener('click',function(e){const b=e.target.closest('.gallery-prev,.gallery-next');if(!b)return;const t=b.closest('.article-gallery-carousel').querySelector('.gallery-track');t.scrollBy({left:t.clientWidth*(b.classList.contains('gallery-next')?0.92:-0.92),behavior:'smooth'});});</script>"""

def render_galleries(galleries):
    out=[]
    for g in galleries or []:
        imgs=g.get('images') or []
        if not imgs: continue
        title=esc(g.get('title',''))
        title_html=f'<h2 class="gallery-title">{title}</h2>' if title else ''
        if g.get('type') == 'carousel':
            figs=''.join('<figure><img src="'+esc(i.get('src',''))+'" alt="'+esc(i.get('caption',''))+'" loading="lazy" decoding="async">'+(('<figcaption>'+esc(i.get('caption',''))+'</figcaption>') if i.get('caption') else '')+'</figure>' for i in imgs)
            out.append(title_html+'<div class="article-gallery-carousel"><button class="gallery-prev" type="button" aria-label="Photo précédente">‹</button><div class="gallery-track">'+figs+'</div><button class="gallery-next" type="button" aria-label="Photo suivante">›</button></div>')
        else:
            cols=str(g.get('columns','3'))
            if cols not in ('2','3','4'): cols='3'
            figs=''.join('<figure><img src="'+esc(i.get('src',''))+'" alt="'+esc(i.get('caption',''))+'" loading="lazy" decoding="async">'+(('<figcaption>'+esc(i.get('caption',''))+'</figcaption>') if i.get('caption') else '')+'</figure>' for i in imgs)
            out.append(title_html+'<div class="article-gallery-mosaic cols-'+cols+'">'+figs+'</div>')
    return ''.join(out)

GA_ANALYTICS = '<script defer src="/assets/js/analytics.js?v=1"></script>'

CF_ANALYTICS = "<script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{\"token\": \"85a4af337e704192a2b01df76a118d29\"}'></script>"

def load_jsons(folder):
    out = []
    for p in folder.glob("*.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            if d.get("published", True):
                d["_source_path"] = p.relative_to(ROOT).as_posix()
                out.append(d)
        except Exception as e:
            print("Erreur", p, e)
    return out

def esc(s):
    return html.escape(str(s or ""))

def media_url(value, hosts):
    url = str(value or "").strip()
    try:
        parsed = urlsplit(url)
        if parsed.scheme not in ("https", "http") or parsed.hostname not in hosts:
            return None
        return parsed
    except ValueError:
        return None

def render_deezer(article):
    parsed = media_url(article.get("deezer_url"), ("deezer.com", "www.deezer.com"))
    if not parsed:
        return ""
    match = re.fullmatch(r"/(?:[a-z]{2}/)?(track|album|playlist|artist|podcast|episode)/(\d+)/?", parsed.path)
    if not match:
        return ""
    kind, ident = match.groups()
    height = "180" if kind == "track" else "300"
    src = "https://widget.deezer.com/widget/light/" + kind + "/" + ident
    return '<section class="article-deezer" aria-label="Musique de la sortie"><iframe title="Lecteur Deezer — musique de la sortie" src="' + src + '" width="100%" height="' + height + '" allow="encrypted-media; clipboard-write"></iframe></section>'

def strava_stat(value):
    try:
        number = float(str(value).replace(",", "."))
        if not 0 <= number < float("inf"):
            return ""
        return f"{number:g}".replace(".", ",")
    except (ValueError, TypeError):
        return ""

def render_strava(article):
    parsed = media_url(article.get("strava_url"), ("strava.com", "www.strava.com", "strava-embeds.com", "strava.app.link"))
    if not parsed:
        return ""
    if parsed.hostname == "strava.app.link":
        if not re.fullmatch(r"/[A-Za-z0-9_-]+/?", parsed.path):
            return ""
        url = "https://strava.app.link" + parsed.path
    else:
        pattern = r"/activity/(\d+)/?" if parsed.hostname == "strava-embeds.com" else r"/activities/(\d+)(?:/flyover)?/?"
        match = re.fullmatch(pattern, parsed.path)
        if not match:
            return ""
        url = "https://www.strava.com/activities/" + match.group(1)
    stats = []
    distance = strava_stat(article.get("strava_distance_km"))
    elevation = strava_stat(article.get("strava_elevation_m"))
    if distance:
        stats.append('<div><dt>Distance</dt><dd>' + distance + '<small> km</small></dd></div>')
    if elevation:
        stats.append('<div><dt>Dénivelé positif</dt><dd>' + elevation + '<small> m D+</small></dd></div>')
    logo = '<svg class="strava-logo" viewBox="0 0 40 40" width="32" height="32" aria-hidden="true" focusable="false"><path fill="currentColor" d="M17 3 5 25h8l4-8 4 8h8L17 3zm12 22-4 8-4-8h-7l11 15 11-15z"/></svg>'
    stat_html = '<dl class="strava-stats"' + ('' if stats else ' hidden') + '>' + ''.join(stats) + '</dl>'
    source = esc(article.get("_source_path", ""))
    return '<section class="article-strava" aria-label="Sortie Strava" data-source="' + source + '"><a class="strava-outing-link" href="' + esc(url) + '" target="_blank" rel="noopener noreferrer"><span class="strava-brand">' + logo + '<span>STRAVA</span></span><span class="strava-cta">Voir la sortie <span aria-hidden="true">↗</span></span></a>' + stat_html + '</section><script defer src="/assets/js/article-strava.js?v=5.0.7"></script>'

def render_instagram(article):
    parsed = media_url(article.get("instagram_url"), ("instagram.com", "www.instagram.com"))
    if not parsed:
        return ""
    match = re.fullmatch(r"/(p|reel|tv)/([A-Za-z0-9_-]+)/?", parsed.path)
    if not match:
        return ""
    kind, ident = match.groups()
    src = "https://www.instagram.com/" + kind + "/" + ident + "/embed/"
    return '<section class="article-instagram" aria-label="Photos de la sortie sur Instagram"><h2>La sortie sur Instagram</h2><iframe title="Publication Instagram de la sortie" src="' + src + '" width="540" height="2200" loading="lazy" allowfullscreen></iframe></section>'

def inline_md(s):
    s = esc(s)
    # Markdown autorise un titre facultatif après l'URL : ![alt](photo.jpg "Crédit").
    # Il ne faut pas inclure ce titre dans l'attribut src.
    def image_tag(match):
        alt, src, title = match.group(1), match.group(2), match.group(3)
        return '<img src="' + src + '" alt="' + alt + '"' + ((' title="' + title + '"') if title else '') + ' loading="lazy" decoding="async">'
    s = re.sub(r'!\[([^\]]*)\]\(([^\s)]+)(?:\s+&quot;([^)]*?)&quot;)?\)', image_tag, s)
    s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'<a href="\2">\1</a>', s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'\*(.+?)\*', r'<em>\1</em>', s)
    return s

def markdown_to_html(text, galleries=None):
    if not text:
        return ""
    # Les blocs peuvent arriver sous forme de Markdown ou de HTML depuis Decap.
    # Les traiter dans les deux cas, après la conversion du texte.
    gallery_pattern = r'(?:<p>\s*)?\[\[\s*galerie\s*:\s*(\d+)\s*\]\](?:\s*</p>)?'
    has_gallery_positions = bool(re.search(gallery_pattern, text, re.I))

    def finish(html_text):
        used = set()
        def insert_gallery(match):
            index = int(match.group(1)) - 1
            if galleries is None or index < 0 or index >= len(galleries) or index in used:
                return ''
            used.add(index)
            return render_galleries([galleries[index]])

        if galleries is not None:
            html_text = re.sub(gallery_pattern, insert_gallery, html_text, flags=re.I)
            if not has_gallery_positions:
                html_text += '\n' + render_galleries(galleries)

        def insert_photo(match):
            width, src = match.group(1), match.group(2)
            size = width if width == '100%' else width + 'px'
            return '<figure class="article-photo-sized"><img src="' + esc(src.strip()) + '" alt="" loading="lazy" decoding="async" style="width:100%;max-width:' + size + '"></figure>'
        return re.sub(r'(?:<p>\s*)?\[\[photo:(600|800|1200|1600|100%):([^\]\n]+)\]\](?:\s*</p>)?', insert_photo, html_text)

    if re.search(r"<(p|h[1-6]|figure|div|ul|ol|blockquote|img|table)\b", text, re.I):
        return finish(text)
    lines = text.replace("\r\n", "\n").split("\n")
    out, in_ul, in_ol = [], False, False
    for line in lines:
        if not line.strip():
            if in_ul:
                out.append("</ul>"); in_ul = False
            if in_ol:
                out.append("</ol>"); in_ol = False
            continue
        if galleries is not None:
            photo_match = re.fullmatch(r'\s*\[\[photo:(600|800|1200|1600|100%):([^\]\n]+)\]\]\s*', line)
            if photo_match:
                if in_ul: out.append('</ul>'); in_ul = False
                if in_ol: out.append('</ol>'); in_ol = False
                width, src = photo_match.groups()
                out.append('<figure class="article-photo-sized"><img src="' + esc(src.strip()) + '" alt="" loading="lazy" decoding="async" style="width:100%;max-width:' + (width if width == '100%' else width + 'px') + '"></figure>')
                continue
        m = re.match(r"^(#{1,4})\s+(.+)$", line)
        if m:
            n = len(m.group(1))
            out.append(f"<h{n}>{inline_md(m.group(2))}</h{n}>")
            continue
        m = re.match(r"^\s*[-*]\s+(.+)$", line)
        if m:
            if in_ol:
                out.append("</ol>"); in_ol = False
            if not in_ul:
                out.append("<ul>"); in_ul = True
            out.append("<li>" + inline_md(m.group(1)) + "</li>")
            continue
        m = re.match(r"^\s*\d+\.\s+(.+)$", line)
        if m:
            if in_ul:
                out.append("</ul>"); in_ul = False
            if not in_ol:
                out.append("<ol>"); in_ol = True
            out.append("<li>" + inline_md(m.group(1)) + "</li>")
            continue
        if in_ul:
            out.append("</ul>"); in_ul = False
        if in_ol:
            out.append("</ol>"); in_ol = False
        out.append("<p>" + inline_md(line) + "</p>")
    if in_ul:
        out.append("</ul>")
    if in_ol:
        out.append("</ol>")
    return finish("\n".join(out))

def header():
    links = '<a href="/pages/nos-sorties.html">Calendrier route</a><a href="/pages/gravel.html">Gravel</a><a href="/sorties.html">Archives</a><a href="/pages/les-copains.html">Les copains</a><a href="/pages/nos-velos.html">Nos vélos</a><a href="/pages/boutique.html">Boutique</a><a href="/pages/documents.html">Documents</a>'
    apps = '<a class="association-app" href="https://dodecaudax.200alaronde.fr/" target="_blank" rel="noopener">Cols &amp; Dodecaudax</a><a class="association-app" href="https://brevets.200alaronde.fr/" target="_blank" rel="noopener">Brevets</a><a class="association-app" href="https://lebonbraquet.200alaronde.fr/" target="_blank" rel="noopener">Bon braquet</a>'
    contact = '<a href="https://chat.whatsapp.com/LlSf99E2niNATpJlFxNskL" target="_blank" rel="noopener">WhatsApp</a><a href="/pages/contact.html">Contact</a>'
    desktop_apps = '<a class="association-app apps-hub-link" href="/pages/applications.html">Applications</a>'
    mobile_apps = desktop_apps
    return '<header><div class="wrap"><nav><a class="brand" href="/"><img src="/assets/img/logo-200alaronde-round.png" alt="Logo 200 à la ronde"><span>200 À LA RONDE</span></a><div class="navlinks">' + links + desktop_apps + contact + '</div><details class="mobile-nav"><summary aria-label="Ouvrir le menu">☰</summary><div class="mobile-navlinks">' + links + mobile_apps + contact + '</div></details></nav></div></header>'

def clean_text(s):
    s = re.sub(r'<[^>]+>', ' ', str(s or ''))
    return re.sub(r'\s+', ' ', s).strip()

def absolute_url(path):
    if not path:
        return SITE_URL + DEFAULT_IMAGE
    if str(path).startswith(('http://','https://')):
        return str(path)
    return SITE_URL + ('/' if not str(path).startswith('/') else '') + str(path)

def meta_description(desc, fallback=''):
    text = clean_text(desc) or clean_text(fallback) or DEFAULT_DESC
    return text[:160].rstrip()

def jsonld_script(data):
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False) + '</script>'

def shell(title, content, desc="", path="/", image="", kind="WebPage", date="", seo_title=""):
    page_title = (seo_title or title or SITE_NAME).strip()
    full_title = page_title if SITE_NAME.lower() in page_title.lower() else page_title + ' - ' + SITE_NAME
    canonical = SITE_URL + (path if path.startswith('/') else '/' + path)
    description = meta_description(desc, title)
    og_image = absolute_url(image or DEFAULT_IMAGE)
    data = {
        '@context':'https://schema.org', '@type': kind, 'name': page_title, 'headline': page_title,
        'description': description, 'url': canonical, 'inLanguage':'fr-FR', 'image': og_image,
        'publisher': {'@type':'Organization','name':SITE_NAME,'url':SITE_URL,'logo':{'@type':'ImageObject','url':absolute_url(DEFAULT_IMAGE)}}
    }
    if kind == 'Article' and date:
        data['datePublished'] = date
        data['dateModified'] = date
        data['author'] = {'@type':'Organization','name':SITE_NAME}
    head = (
        '<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>' + esc(full_title) + '</title><meta name="description" content="' + esc(description) + '">'
        '<link rel="canonical" href="' + esc(canonical) + '">'
        '<meta property="og:locale" content="fr_FR"><meta property="og:site_name" content="' + SITE_NAME + '">'
        '<meta property="og:type" content="' + ('article' if kind == 'Article' else 'website') + '">'
        '<meta property="og:title" content="' + esc(full_title) + '"><meta property="og:description" content="' + esc(description) + '">'
        '<meta property="og:url" content="' + esc(canonical) + '"><meta property="og:image" content="' + esc(og_image) + '">'
        '<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="' + esc(full_title) + '">'
        '<meta name="twitter:description" content="' + esc(description) + '"><meta name="twitter:image" content="' + esc(og_image) + '">'
        '<link rel="stylesheet" href="/assets/css/site.css?v=5.0.8"><link rel="stylesheet" href="/assets/css/gallery-responsive.css?v=5.1.4">' + jsonld_script(data)
    )
    body_class = ' class="gravel-page"' if path == '/pages/gravel.html' else ''
    return '<!doctype html><html lang="fr"><head>' + head + '</head><body' + body_class + '><div class="site-version">v5.1.13</div>' + header() + '<main>' + content + '</main><footer><div class="wrap">200 à la ronde · Grenoble · Cyclisme longue distance</div></footer>' + CAROUSEL_JS + CF_ANALYTICS + GA_ANALYTICS + '</body></html>'

articles = load_jsons(ROOT/"content"/"articles")
articles.sort(key=lambda x: x.get("date",""), reverse=True)

(ROOT/"articles").mkdir(exist_ok=True)
for a in articles:
    slug = a.get("slug") or re.sub(r"[^a-z0-9-]+", "-", a.get("title","").lower()).strip("-")
    body = markdown_to_html(a.get("body",""), a.get('galleries') or [])
    featured = ""
    if a.get("featured_image"):
        featured = '<figure class="hero-image"><img src="' + esc(a["featured_image"]) + '" alt="' + esc(a.get("title","")) + '" fetchpriority="high"></figure>'
    content = '<div class="wrap page-head"><div class="eyebrow">' + esc(a.get("category","")) + ' · ' + esc(a.get("date","")) + '</div></div><div class="wrap content-shell"><article class="article"><h1>' + esc(a.get("title","")) + '</h1>' + render_deezer(a) + render_strava(a) + featured + body + render_instagram(a) + '</article></div>'
    seo_desc = a.get("seo_description") or a.get("summary","") or clean_text(a.get("body",""))
    (ROOT/"articles"/f"{slug}.html").write_text(shell(a.get("title","Article"), content, seo_desc, path=f"/articles/{slug}.html", image=a.get("featured_image", ""), kind="Article", date=a.get("date", ""), seo_title=a.get("seo_title", "")), encoding="utf-8")

(ROOT/"pages").mkdir(exist_ok=True)
def sorties_months_html(p):
    if p.get("slug") not in ("nos-sorties", "gravel") or not p.get("months"):
        return markdown_to_html(p.get("body", ""))

    is_gravel = p.get("slug") == "gravel"
    prefix = "gravel" if is_gravel else "sorties"
    parts = []
    for m in sorted(p.get("months", []), key=lambda x: int(x.get("month", 99))):
        num = int(m.get("month", 0) or 0)
        parsed_url = urlsplit(str(m.get("registration_url", "")).strip())
        is_open = parsed_url.scheme in ("http", "https") and bool(parsed_url.netloc)
        card_class = "month-open" if is_open else "month-soon"
        status = "Inscriptions ouvertes" if is_open else "À venir"
        status_class = ' open' if is_open else ''
        card = '<section class="month-card '+card_class+'" data-month="'+str(num)+'"><div class="month-name">'+esc(m.get("name", ""))+'</div><div class="month-status'+status_class+'">'+status+'</div>'
        info = str(m.get("outing_info", "") or "").strip()
        if info:
            card += '<p class="month-info">' + esc(info) + '</p>'
        if is_open:
            url = str(m.get("registration_url", "")).strip()
            card += '<a class="month-link" href="'+esc(url)+'" target="_blank" rel="noopener">Inscription</a>'
        else:
            card += '<p>Les inscriptions ne sont pas encore ouvertes.</p>'
        parts.append(card+'</section>')

    fallback_cards = ''.join(parts)
    intro = esc(p.get("intro", ""))
    note = esc(p.get("departure_note", ""))
    note_html = '<blockquote class="departure-note" id="sorties-note"><p>'+note+'</p></blockquote>' if note else '<blockquote class="departure-note" id="sorties-note" hidden><p></p></blockquote>'

    script = """<script>(function(){
const SOURCE='/content/pages/GRAVEL_SOURCE';
const grid=document.getElementById('sorties-grid');
const intro=document.getElementById('sorties-intro');
const note=document.getElementById('sorties-note');
function escHtml(v){return String(v??'').replace(/[&<>\\\"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','\\\"':'&quot;',\"'\":'&#39;'}[c]})}
function validUrl(v){try{const u=new URL(String(v||'').trim());return u.protocol==='https:'||u.protocol==='http:'}catch(e){return false}}
function render(data){
  if(!data||!Array.isArray(data.months)) return;
  if(intro&&typeof data.intro==='string') intro.textContent=data.intro;
  if(note){const txt=String(data.departure_note||'').trim();note.hidden=!txt;const p=note.querySelector('p');if(p)p.textContent=txt;}
  const months=[...data.months].sort((a,b)=>Number(a.month||99)-Number(b.month||99));
  grid.innerHTML=months.map(function(m){
    const num=Number(m.month||0);
    const url=String(m.registration_url||'').trim();
    const open=validUrl(url);
    const info=String(m.outing_info||'').trim();
    return '<section class=\"month-card '+(open?'month-open':'month-soon')+'\" data-month=\"'+num+'\">'+
      '<div class=\"month-name\">'+escHtml(m.name||'')+'</div>'+
      '<div class=\"month-status'+(open?' open':'')+'\">'+(open?'Inscriptions ouvertes':'À venir')+'</div>'+
      (info?'<p class=\"month-info\">'+escHtml(info)+'</p>':'')+
      (open?'<a class=\"month-link\" href=\"'+escHtml(url)+'\" target=\"_blank\" rel=\"noopener\">Inscription</a>':'<p>Les inscriptions ne sont pas encore ouvertes.</p>')+
      '</section>';
  }).join('');
}
fetch(SOURCE+'?v='+Date.now(),{cache:'no-store'}).then(function(r){if(!r.ok)throw new Error('HTTP '+r.status);return r.json()}).then(render).catch(function(e){console.warn('Configuration sorties: fallback local utilisé',e)});
})();</script>"""

    if is_gravel:
        script = script.replace('GRAVEL_SOURCE','gravel.json').replace("'sorties-grid'","'gravel-grid'").replace("'sorties-intro'","'gravel-intro'").replace("'sorties-note'","'gravel-note'").replace(".month-card[data-month]","#gravel-grid .month-card[data-month]")
        note_html = note_html.replace('sorties-note','gravel-note')
        return '<div class="gravel-calendar"><p class="sorties-intro" id="gravel-intro">'+intro+'</p><div class="sorties-grid" id="gravel-grid">'+fallback_cards+'</div>'+note_html+'<figure class="gravel-logo-footer"><img src="/assets/img/logo-gravel.png" alt="200alaronde.fr — Gravel" loading="lazy"></figure></div>'+script
    script = script.replace('GRAVEL_SOURCE','nos-sorties.json')
    return '<p class="sorties-intro" id="sorties-intro">'+intro+'</p><div class="sorties-grid" id="sorties-grid">'+fallback_cards+'</div>'+note_html+script

for p in load_jsons(ROOT/"content"/"pages"):
    slug=p.get("slug") or "page"; rendered_body=sorties_months_html(p)
    content='<div class="wrap page-head"><div class="eyebrow">200 à la ronde</div></div><div class="wrap content-shell"><article class="article"><h1>'+esc(p.get("title",""))+'</h1>'+rendered_body+'</article></div>'
    seo_desc=p.get("seo_description") or clean_text(p.get("intro","")) or clean_text(p.get("body",""))
    (ROOT/"pages"/f"{slug}.html").write_text(shell(p.get("title","Page"),content,seo_desc,path=f"/pages/{slug}.html",seo_title=p.get("seo_title","")),encoding="utf-8")

# Boutique : chaque fiche est modifiable depuis l'administration.
products = [p for p in load_jsons(ROOT/"content"/"boutique") if p.get("active", True)]
products.sort(key=lambda p: p.get("title", "").casefold())
product_cards = []
for product in products:
    image = product.get("image", "")
    picture = '<img src="' + esc(image) + '" alt="' + esc(product.get("title", "")) + '" loading="lazy">' if image else ''
    price = '<p class="shop-price">' + esc(product["price"]) + '</p>' if product.get("price") else ''
    description = '<p>' + esc(product.get("description", "")) + '</p>'
    url = product.get("url", "")
    order = '<a class="btn primary" href="' + esc(url) + '" target="_blank" rel="noopener noreferrer">Précommander sur AssoConnect</a>' if url.startswith("https://") else ''
    product_cards.append('<article class="card shop-product">' + picture + '<div class="card-body"><div class="meta">' + esc(product.get("status", "")) + '</div><h2>' + esc(product.get("title", "")) + '</h2>' + description + price + order + '</div></article>')
shop_body = '<div class="wrap page-head"><div class="eyebrow">200 à la ronde</div><h1>Boutique</h1><p class="lead">Les produits de l’association, à retrouver ici au fil des ventes et précommandes.</p></div><section class="wrap shop-grid">' + (''.join(product_cards) or '<p>Aucun produit disponible actuellement.</p>') + '</section>'
(ROOT/"pages"/"boutique.html").write_text(shell("Boutique", shop_body, "Boutique de 200 à la ronde : produits et précommandes de l’association.", path="/pages/boutique.html"), encoding="utf-8")

MONTHS_FR = {1:"Janvier",2:"Février",3:"Mars",4:"Avril",5:"Mai",6:"Juin",7:"Juillet",8:"Août",9:"Septembre",10:"Octobre",11:"Novembre",12:"Décembre"}

def _archive_summary(a):
    summary = a.get("summary","") or re.sub(r'<[^>]+>', ' ', a.get("body",""))
    summary = re.sub(r'\s+', ' ', summary).strip()
    return summary[:177].rstrip() + "…" if len(summary) > 180 else summary

def _archive_first_image(body):
    m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', body or "", re.I)
    return m.group(1) if m else ""

def _archive_card(a):
    slug = esc(a.get("slug",""))
    d = a.get("date","")
    try:
        y,m,day = [int(x) for x in d.split("-")[:3]]
        date_fr = f"{day:02d}/{m:02d}/{y}"
    except Exception:
        date_fr = d
    img = a.get("featured_image") or _archive_first_image(a.get("body",""))
    media = ('<a class="archive-media" href="/articles/' + slug + '.html"><img src="' + esc(img) + '" alt="' + esc(a.get("title","")) + '" loading="lazy" decoding="async"></a>') if img else ''
    return ('<article class="archive-card">' + media + '<div class="archive-card-body"><div class="archive-card-top"><span class="archive-date">' + esc(date_fr) + '</span></div>'
            '<div class="archive-cat">' + esc(a.get("category","")) + '</div><h3>' + esc(a.get("title","")) + '</h3>'
            '<p>' + esc(_archive_summary(a)) + '</p><a class="archive-link" href="/articles/' + slug + '.html">Lire le récit</a></div></article>')

groups = {}
for a in articles:
    # Archives : uniquement les articles explicitement sélectionnés dans l’administration.
    if not a.get("show_in_archives", False):
        continue
    try:
        y,m,_ = [int(x) for x in a.get("date","").split("-")[:3]]
    except Exception:
        continue
    groups.setdefault(y, {}).setdefault(m, []).append(a)

years = sorted(groups, reverse=True)
year_nav = '<div class="archive-year-nav">' + ''.join('<a href="#annee-' + str(y) + '">' + str(y) + '</a>' for y in years) + '</div>'
year_sections = []
for y in years:
    months = []
    year_count = sum(len(v) for v in groups[y].values())
    for m in sorted(groups[y], reverse=True):
        items = groups[y][m]
        label = 'publication' if len(items)==1 else 'publications'
        months.append('<section class="archive-month-section"><div class="archive-month-head"><h3>' + MONTHS_FR[m] + '</h3><span>' + str(len(items)) + ' ' + label + '</span></div><div class="archive-cards">' + ''.join(_archive_card(a) for a in items) + '</div></section>')
    label = 'publication' if year_count==1 else 'publications'
    year_sections.append('<section class="archive-year" id="annee-' + str(y) + '"><div class="archive-year-head"><h2>' + str(y) + '</h2><span>' + str(year_count) + ' ' + label + '</span></div>' + ''.join(months) + '</section>')

sorties = '<div class="wrap page-head"><div class="eyebrow">Archives</div><h1>Archives des sorties de l\'association</h1><p class="lead">Récits des sorties de 200 à la ronde, classées par année et par mois</p>' + year_nav + '</div><div class="wrap archives-shell">' + ''.join(year_sections) + '</div>'
(ROOT/"sorties.html").write_text(shell("Les sorties", sorties, "Archives des sorties longue distance, Dodecaudax et BRM de 200 à la ronde, classées par année et par mois.", path="/sorties.html"), encoding="utf-8")
# Les copains : catégories dédiées, ordre alphabétique, sans dates.
def _copains_sort_key(article):
    import unicodedata
    title = html.unescape(article.get("title", ""))
    title = re.sub(r"^\s*\[[^\]]*\]\s*", "", title)
    title = ''.join(c for c in unicodedata.normalize('NFKD', title.casefold()) if not unicodedata.combining(c))
    return title.strip()

copains = sorted((a for a in articles if str(a.get("category", "")).strip().casefold() in {"magasin", "artisan"}), key=_copains_sort_key)
copains_cards = ''.join(re.sub(r'<div class="archive-card-top">.*?</div>', '', _archive_card(a), flags=re.S).replace('Lire le récit', 'En savoir plus') for a in copains)
copains_body = '<div class="wrap page-head"><div class="eyebrow">Les copains</div><h1>Les copains</h1><p class="lead">les rencontres de 200àlaronde</p></div><div class="wrap archives-shell"><div class="archive-cards">' + (copains_cards or '<p>Aucun article dans ces catégories pour le moment.</p>') + '</div></div>'
(ROOT/"pages"/"les-copains.html").write_text(shell("Les copains", copains_body, "Les magasins et artisans rencontrés par 200 à la ronde, classés par ordre alphabétique.", path="/pages/les-copains.html"), encoding="utf-8")

# Nos vélos : articles de la catégorie dédiée, du plus récent au plus ancien.
velos = [a for a in articles if str(a.get("category", "")).strip().casefold() in {"nos vélos", "nos velos"}]
velos_cards = ''.join(_archive_card(a) for a in velos)
velos_body = '<div class="wrap page-head"><div class="eyebrow">200 à la ronde</div><h1>Nos vélos</h1><p class="lead">Les vélos de nos adhérents, leurs montages et leurs aventures.</p></div><div class="wrap archives-shell"><div class="archive-cards">' + (velos_cards or '<p>Aucun vélo présenté pour le moment. Retrouvez bientôt nos montures ici !</p>') + '</div></div>'
(ROOT/"pages"/"nos-velos.html").write_text(shell("Nos vélos", velos_body, "Les vélos des adhérents de 200 à la ronde : présentations et montages.", path="/pages/nos-velos.html"), encoding="utf-8")

print("Site généré :", len(articles), "articles")


# --- V3.6.3 : accueil dynamique, jusqu'à 25 articles classés par date ---
def _home_first_image(body):
    m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', body or "", re.I)
    return m.group(1) if m else ""

def _home_card(a):
    img = a.get("featured_image") or _home_first_image(a.get("body",""))
    img_tag = '<img src="' + esc(img) + '" alt="' + esc(a.get("title","")) + '" loading="lazy" decoding="async">' if img else ""
    summary = a.get("summary","") or re.sub(r'<[^>]+>', ' ', a.get("body",""))
    summary = re.sub(r'\s+', ' ', summary).strip()
    if len(summary) > 220:
        summary = summary[:219].rstrip() + "…"
    slug = a.get("slug","")
    return (
        '<article class="card" data-category="' + esc(a.get("category", "")) + '">' + img_tag +
        '<div class="card-body">'
        '<div class="meta">' + esc(a.get("date","")) + ' · ' + esc(a.get("category","")) + '</div>'
        '<h3>' + esc(a.get("title","")) + '</h3>'
        '<p>' + esc(summary) + '</p>'
        '<a class="more" href="/articles/' + esc(slug) + '.html">Lire le récit →</a>'
        '</div></article>'
    )

home_path = ROOT/"index.html"
if home_path.exists():
    home = home_path.read_text(encoding="utf-8")
    block = (
        '<!-- HOME_ARTICLES_START -->'
        '<div class="home-filter-bar"><label for="home-category">Catégorie</label><select id="home-category" aria-label="Filtrer les articles par catégorie"><option value="">Toutes les catégories</option>' + ''.join('<option value="' + esc(c) + '">' + esc(c) + '</option>' for c in sorted({str(a.get("category", "")).strip() for a in articles if str(a.get("category", "")).strip()}, key=str.casefold)) + '</select></div>'
        '<div class="grid home-articles">' + "".join(_home_card(a) for a in articles) + '</div>'
        '<p id="home-no-results" hidden>Aucun article dans cette catégorie.</p>'
        '<script defer src="/assets/js/home-categories.js?v=5.1.12"></script>'
        '<div class="actions"><a class="btn" href="/sorties.html">Voir tous les articles</a></div>'
        '<!-- HOME_ARTICLES_END -->'
    )
    if '<!-- HOME_ARTICLES_START -->' in home:
        home = re.sub(r'<!-- HOME_ARTICLES_START -->.*?<!-- HOME_ARTICLES_END -->', block, home, count=1, flags=re.S)
    home = re.sub(r'<div class="site-version">v[^<]+</div>', '<div class="site-version">v5.1.13</div>', home, count=1)
    home = re.sub(r'/assets/css/site\.css\?v=[^"\']+', '/assets/css/site.css?v=5.1.13', home, count=1)
    home = re.sub(r'<div class="site-version">v[^<]+</div>', '<div class="site-version">v5.1.13</div>', home, count=1)
    home = re.sub(r'/assets/css/site\.css\?v=[^"\']+', '/assets/css/site.css?v=5.1.13', home, count=1)
    home = home.replace('https://roadbook.200alaronde.fr/', 'https://brevets.200alaronde.fr/').replace('>Roadbook</a>', '>Brevets</a>')
    home = home.replace('<a href="/pages/boutique.html">Boutique</a>', '<a href="/pages/nos-velos.html">Nos vélos</a><a href="/pages/boutique.html">Boutique</a>') if '/pages/nos-velos.html' not in home else home
    home_path.write_text(home, encoding="utf-8")


# --- V3.6.4 : suppression des boutons d’action du hero de la page d’accueil ---


# --- V3.7.13 : SEO technique + Cloudflare Web Analytics ---
def _published_routes():
    routes = [("/", "1.0"), ("/sorties.html", "0.8"), ("/pages/les-copains.html", "0.8"), ("/pages/nos-velos.html", "0.8"), ("/pages/boutique.html", "0.8")]
    for p in load_jsons(ROOT/"content"/"pages"):
        slug = p.get("slug") or "page"
        if slug != "versions":
            routes.append((f"/pages/{slug}.html", "0.8"))
    for a in articles:
        slug = a.get("slug") or re.sub(r"[^a-z0-9-]+", "-", a.get("title","").lower()).strip("-")
        routes.append((f"/articles/{slug}.html", "0.7"))
    return routes

def _write_sitemap():
    urls = []
    for path, priority in _published_routes():
        urls.append('  <url><loc>' + esc(SITE_URL + path) + '</loc><priority>' + priority + '</priority></url>')
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + '\n'.join(urls) + '\n</urlset>\n'
    sitemap_path = ROOT / "sitemap.xml"
    tmp_path = ROOT / "sitemap.xml.tmp"
    tmp_path.write_text(xml, encoding="utf-8")
    tmp_path.replace(sitemap_path)
    # Fail the Netlify build rather than deploy an HTML/fallback response as sitemap.
    check = sitemap_path.read_text(encoding="utf-8").lstrip()
    if not check.startswith('<?xml version="1.0"') or '<urlset' not in check:
        raise RuntimeError("sitemap.xml generation failed: valid XML sitemap was not produced")

def _write_robots():
    robots = "User-agent: *\nAllow: /\nDisallow: /admin/\n\nSitemap: " + SITE_URL + "/sitemap.xml\n"
    robots_path = ROOT / "robots.txt"
    robots_path.write_text(robots, encoding="utf-8")

def _patch_home_seo():
    p = ROOT/"index.html"
    if not p.exists(): return
    h = p.read_text(encoding="utf-8")
    h = h.replace('site.css?v=3.8.1', 'site.css?v=4.0.0').replace('site.css?v=3.8.2', 'site.css?v=4.0.0').replace('>v3.8.6<', '>v5.1.10<')
    h = re.sub(r'<link rel="canonical"[^>]*>', '', h)
    h = re.sub(r'<meta property="og:[^"]+"[^>]*>', '', h)
    h = re.sub(r'<meta name="twitter:[^"]+"[^>]*>', '', h)
    h = re.sub(r'<script type="application/ld\+json">.*?</script>', '', h, flags=re.S)
    h = h.replace(CF_ANALYTICS, '')
    canonical = SITE_URL + '/'
    desc = DEFAULT_DESC
    data = {'@context':'https://schema.org','@type':'WebSite','name':SITE_NAME,'url':SITE_URL,'description':desc,'inLanguage':'fr-FR','publisher':{'@type':'Organization','name':SITE_NAME,'url':SITE_URL,'logo':{'@type':'ImageObject','url':absolute_url(DEFAULT_IMAGE)}}}
    seo = ('<link rel="canonical" href="' + canonical + '">'
           '<meta property="og:locale" content="fr_FR"><meta property="og:site_name" content="' + SITE_NAME + '"><meta property="og:type" content="website">'
           '<meta property="og:title" content="200 à la ronde — Cyclisme longue distance"><meta property="og:description" content="' + esc(desc) + '">'
           '<meta property="og:url" content="' + canonical + '"><meta property="og:image" content="' + absolute_url(DEFAULT_IMAGE) + '">'
           '<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="200 à la ronde — Cyclisme longue distance">'
           '<meta name="twitter:description" content="' + esc(desc) + '"><meta name="twitter:image" content="' + absolute_url(DEFAULT_IMAGE) + '">' + jsonld_script(data))
    h = h.replace('</head>', seo + '</head>')
    h = h.replace('</body>', CF_ANALYTICS + '</body>')
    p.write_text(h, encoding="utf-8")

def _patch_404():
    p = ROOT/"404.html"
    if not p.exists(): return
    h = p.read_text(encoding='utf-8').replace('site.css?v=3.8.1','site.css?v=4.0.0').replace('site.css?v=3.8.2','site.css?v=4.0.0').replace('>v3.8.6<','>v5.1.11<')
    if 'name="robots"' not in h:
        h = h.replace('</head>','<meta name="robots" content="noindex,follow"></head>')
    if 'static.cloudflareinsights.com/beacon.min.js' not in h:
        h = h.replace('</body>', CF_ANALYTICS + '</body>')
    p.write_text(h, encoding='utf-8')

_patch_home_seo()
_patch_404()
_write_sitemap()
_write_robots()

# Keep release notes in source control, without publishing a history page.
(ROOT / 'pages' / 'versions.html').unlink(missing_ok=True)
# Netlify forced redirects also protect raw release-note files in the publish root.
redirects_path = ROOT / '_redirects'
redirects_text = redirects_path.read_text(encoding='utf-8') if redirects_path.exists() else ''
private_history_routes = ['/pages/versions', '/pages/versions.html', '/pages/versions/', '/changelog.md', '/CHANGELOG.md']
private_history_rules = ''.join(route + ' /404.html 404!\n' for route in private_history_routes)
redirects_text = '\n'.join(line for line in redirects_text.splitlines() if not any(line.startswith(route + ' ') for route in private_history_routes))
redirects_path.write_text(private_history_rules + redirects_text + ('\n' if redirects_text else ''), encoding='utf-8')

# Include consent-controlled analytics on every public page, including retained pages.
for page in ROOT.rglob('*.html'):
    if 'admin' in page.relative_to(ROOT).parts:
        continue
    markup = page.read_text(encoding='utf-8')
    updated = markup.replace('>À venir</a>', '>Calendrier route</a>').replace('>Gravel</a>', '>Calendrier gravel</a>')
    if GA_ANALYTICS not in updated:
        updated = updated.replace('</head>', GA_ANALYTICS + '</head>')
    if page == ROOT / 'index.html':
        updated = updated.replace('Classement Dodecaudax', 'Application Cols &amp; Dodecaudax').replace('Application Cols et challenges Dodecaudax', 'Application Cols &amp; Dodecaudax')
    updated = re.sub(r'<header\b[^>]*>.*?</header>', lambda match: header(), updated, flags=re.S)
    updated = re.sub(r'/assets/css/navigation-apps\.css\?v=[0-9.]+', '/assets/css/navigation-apps.css?v=5.1.10', updated)
    if '/assets/css/navigation-apps.css' not in updated:
        updated = updated.replace('</head>', '<link rel="stylesheet" href="/assets/css/navigation-apps.css?v=5.1.5"></head>')
    updated = re.sub(r'(<div class="site-version">)v[^<]+', r'\g<1>v5.1.13', updated)
    updated = re.sub(r'<div class="wrap">\s*<a\b[^>]*href=["\']/pages/versions(?:\.html)?["\'][^>]*>.*?</a>\s*</div>', '', updated, flags=re.S)
    updated = re.sub(r'<a\b[^>]*href=["\']/pages/versions(?:\.html)?["\'][^>]*>.*?</a>', '', updated, flags=re.S)
    if updated != markup:
        page.write_text(updated, encoding='utf-8')


