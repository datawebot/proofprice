"""Make Streamlit look like the ProofPrice design.

Same tokens as the proposal page: Instrument Serif for display, DM Sans for
everything else, a near-white ground with white cards lifted on a soft shadow,
pill buttons, and a dashed drop zone. Nothing monospace, no default blue.
"""
import re

TOKENS = """
:root{
  --bg:#FAFAF9; --surface:#FFFFFF; --surface-2:#F4F4F2; --surface-3:#EDEDEA;
  --ink:#141414; --ink-2:#6B6B68; --ink-3:#9A9A96;
  --line:#E8E8E5; --line-2:#DAD9D5;
  --under:#9C4A3F; --under-bg:#FBF1EF;
  --ok:#3F6B4F; --ok-bg:#F0F5F1;
  --hold:#8A6A33; --hold-bg:#FAF4E9;
  --dim:#1C1C1A;
  --shadow-sm:0 1px 2px rgba(20,20,20,.05), 0 4px 12px rgba(20,20,20,.06);
  --shadow-md:0 2px 5px rgba(20,20,20,.06), 0 12px 30px rgba(20,20,20,.10);
  --shadow-lg:0 4px 8px rgba(20,20,20,.07), 0 30px 70px rgba(20,20,20,.16);
  --lamp-1:#E2CFA4; --lamp-2:#D6A694; --lamp-3:#A9C3B3;
  --f-display:'Instrument Serif',Georgia,serif;
  --f-body:'DM Sans',system-ui,-apple-system,'Segoe UI',sans-serif;
  --f-num:'Archivo','DM Sans',system-ui,sans-serif;
}
"""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600;9..40,700&family=Archivo:wdth,wght@92,600;92,700;92,800&display=swap');
__TOKENS__

/* ---------- base ----------
   Streamlit draws its icons as Material Icons ligatures -- the element's text
   is literally "keyboard_arrow_right". Forcing our font on everything made
   those render as letters, so icon elements keep their own font. */
html, body, .stApp, [class*="st-"], button, input, select, textarea{
  font-family:var(--f-body) !important;
}
/* The page reads too light at 400 on a near-white ground, so body text sits at
   500 and anything that labels something sits at 600. */
.stApp, .stApp p, .stApp li, .stApp label, .stApp span, .stApp div{font-weight:500;}
/* Instrument Serif ships one weight only. A hairline of stroke gives the big
   numbers the weight the rest of the page now has, without a second font. */
h1, .dim-band .q{-webkit-text-stroke:.3px currentColor;}
/* Figures: one stocky sans at 700, tight tracking, tabular so columns line up.
   The serif only has a 400, which read as Times next to body text at 500. */
[data-testid="stMetricValue"], .strip .v, .cat .vv, .tile .ct, .pc .big,
.steps .no, .hb .v, .meter .pin b, .meter .end, .chip .pr{
  font-family:var(--f-num) !important; font-weight:700 !important;
  letter-spacing:-.025em; font-variant-numeric:tabular-nums;
}
[data-testid="stIconMaterial"], .material-icons, .material-symbols-rounded,
[data-testid="stIconMaterial"] *, span[translate="no"][aria-hidden="true"]{
  font-family:'Material Symbols Rounded','Material Icons' !important;
}
.stApp{background:var(--bg);}
/* Hiding the whole header also hid the button that re-opens the sidebar, so
   only the toolbar and the coloured strip go; the collapse control is pinned. */
#MainMenu, footer, [data-testid="stDecoration"], [data-testid="stStatusWidget"],
[data-testid="stToolbarActions"], [data-testid="stHeaderActionElements"],
[data-testid="stAppDeployButton"], .stAppDeployButton{
  display:none !important;}
[data-testid="stToolbar"]{background:transparent !important; right:auto !important;
  left:0 !important; padding:0 !important;}
header[data-testid="stHeader"]{background:transparent !important; height:0 !important;
  min-height:0 !important; box-shadow:none !important;}
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapsedControl"]{
  display:flex !important; position:fixed !important; top:.8rem; left:.9rem;
  z-index:999991; background:var(--surface); border:1px solid var(--line-2);
  border-radius:999px; padding:.3rem .35rem; box-shadow:var(--shadow-sm);
}
[data-testid="stSidebarCollapsedControl"] button,
[data-testid="stSidebarCollapseButton"] button{
  background:transparent !important; border:none !important; color:var(--ink) !important;
  box-shadow:none !important; padding:.15rem !important;
}
[data-testid="stExpandSidebarButton"] svg,
[data-testid="stSidebarCollapsedControl"] svg,
[data-testid="stSidebarCollapseButton"] svg{color:var(--ink) !important; fill:var(--ink) !important;}
[data-testid="stSidebarCollapseButton"]{opacity:1 !important; visibility:visible !important;}
.block-container{padding:2.6rem 2rem 5rem; max-width:1140px;}

h1,h2,h3,h4{color:var(--ink); letter-spacing:-.03em; text-wrap:balance;}
h1{font-family:var(--f-display) !important; font-weight:400 !important;
   font-size:clamp(34px,5vw,56px) !important; line-height:1.04 !important;
   letter-spacing:-.025em !important; margin-bottom:.2rem !important;}
h2{font-size:1.55rem !important; font-weight:600 !important;}
h3{font-size:1.18rem !important; font-weight:600 !important;}
p, li, label, .stMarkdown{color:var(--ink-2);}

/* the small grey line under a title */
.sub{color:var(--ink-2); font-size:.88rem; line-height:1.55;
     font-weight:500;}
.lead{color:var(--ink-2); font-size:1.02rem; line-height:1.6;
      max-width:62ch; font-weight:500;}

/* ---------- sidebar ---------- */
[data-testid="stSidebar"]{
  background:var(--surface); border-right:1px solid var(--line);
}
[data-testid="stSidebar"] .block-container{padding-top:2rem;}
.brand{display:flex; align-items:center; gap:.6rem; font-weight:600;
       font-size:1.06rem; letter-spacing:-.03em; color:var(--ink);}
.mk{position:relative; width:17px; height:17px; flex:none; display:inline-block;}
.mk i{position:absolute; width:8px; height:8px; border-radius:50%;
      background:var(--ink); opacity:.82;}
.mk i:nth-child(1){left:0; top:0;}
.mk i:nth-child(2){right:0; top:1px; opacity:.5;}
.mk i:nth-child(3){left:3px; bottom:0; opacity:.66;}

/* ---------- the window card ----------
   Streamlit widgets cannot live inside raw HTML we inject, so the card is
   Streamlit's own bordered container, restyled. */
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div > [data-testid="stVerticalBlock"]){
  background:var(--surface); border:1px solid var(--line) !important;
  border-radius:22px !important; box-shadow:var(--shadow-lg);
  padding:1.5rem 1.7rem !important; margin:.3rem 0 1.4rem;
}
.win-h{display:flex; align-items:center; justify-content:space-between;
       gap:1rem; margin:-.3rem 0 .9rem;}
.win-h .ttl{font-size:1.08rem; font-weight:600; letter-spacing:-.028em;
            color:var(--ink);}
.win-h .mt{font-size:.82rem; color:var(--ink-3);}

/* The sign-in link is an anchor so it opens in this tab. */
a.signin, a.signin:visited{display:block; text-align:center; padding:.55rem 1rem;
  border-radius:999px; background:var(--ink); color:#fff !important;
  text-decoration:none !important; font-weight:600; font-size:.9rem;}
a.signin:hover{opacity:.84;}
button[data-testid="stBaseButton-primary"] p{color:#fff !important;}

/* ---------- buttons: pills ---------- */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button{
  border-radius:999px !important; padding:.55rem 1.4rem !important;
  font-weight:600 !important; font-size:.88rem !important;
  border:1px solid var(--ink) !important; background:var(--ink) !important;
  color:#fff !important; box-shadow:none !important; transition:opacity .15s;
}
.stButton > button:hover, .stDownloadButton > button:hover{opacity:.84;}
.stButton > button[kind="secondary"], button[data-testid="stBaseButton-secondary"]{
  background:var(--surface) !important; color:var(--ink) !important;
  border:1px solid var(--line-2) !important; box-shadow:var(--shadow-sm) !important;
}

/* ---------- file uploader: dashed drop zone ---------- */
[data-testid="stFileUploaderDropzone"]{
  background:var(--surface-2) !important;
  border:1px dashed var(--line-2) !important; border-radius:18px !important;
  padding:2.3rem 1.2rem !important;
}
[data-testid="stFileUploaderDropzone"] button{
  border-radius:999px !important; background:var(--ink) !important;
  color:#fff !important; border:1px solid var(--ink) !important;
  font-weight:500 !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] span{
  font-size:1rem; font-weight:500; color:var(--ink); letter-spacing:-.015em;
}
[data-testid="stFileUploaderDropzoneInstructions"] small{color:var(--ink-3);}

/* ---------- inputs: pill fields with the label above ---------- */
[data-testid="stWidgetLabel"] p, label p{
  font-size:.79rem !important; color:var(--ink-2) !important;
  font-weight:500 !important; padding-left:.2rem;
}
[data-baseweb="select"] > div, [data-baseweb="input"] > div,
.stTextInput input, .stNumberInput input{
  border-radius:999px !important; background:var(--surface-2) !important;
  border:1px solid var(--line) !important; box-shadow:none !important;
  min-height:40px; font-size:.86rem;
}
[data-baseweb="select"] svg{color:var(--ink-3);}
[data-baseweb="popover"] li{font-size:.86rem;}

/* multiselect chips: the light tone comes from primaryColor in config.toml,
   because the chip class names are emotion hashes that change between
   Streamlit versions. Only the text size is set here. */
[data-testid="stMultiSelect"] span{font-size:.78rem;}
/* Streamlit picks the chip's text colour to contrast with primaryColor, which
   is light here, so it chose light-on-light. Force it back to ink. */
[data-testid="stMultiSelect"] span:not([data-testid="stIconMaterial"]),
[data-testid="stMultiSelect"] span:not([data-testid="stIconMaterial"]) *{
  color:var(--ink) !important; -webkit-text-fill-color:var(--ink) !important;
}
[data-testid="stMultiSelect"] [data-baseweb="tag"]{
  border-radius:999px !important; border:1px solid var(--line-2) !important;
}

/* radio, checkbox and slider: primaryColor is light so the selected marks came
   out invisible. Pull them back to ink. */
[role="radiogroup"] label{font-size:.88rem; color:var(--ink-2);}
[data-testid="stRadioOption"] > div > div{
  border-color:var(--line-2) !important; background:var(--surface) !important;
}
[data-testid="stRadioOption"][data-selected="true"] > div > div{
  border-color:var(--ink) !important;
}
[data-testid="stRadioOption"][data-selected="true"] > div > div > div{
  background:var(--ink) !important;
}
[data-testid="stRadioOption"][data-selected="true"] p{
  color:var(--ink) !important; font-weight:500 !important;
}
[data-testid="stCheckbox"] input:checked + span{
  background:var(--ink) !important; border-color:var(--ink) !important;
}
[data-testid="stSlider"] [role="slider"]{
  background:var(--ink) !important; border-color:var(--ink) !important;
  box-shadow:0 0 0 2px var(--surface) !important;
}
[data-testid="stSlider"] [data-baseweb="slider"] > div > div > div:first-child{
  background:var(--ink) !important;
}
[data-testid="stSlider"] [data-testid="stThumbValue"]{
  color:var(--ink) !important; font-size:.78rem !important;
}
[data-testid="stSlider"] [data-testid="stTickBar"]{display:none !important;}

/* ---------- metric tiles ---------- */
[data-testid="stMetric"]{
  background:var(--surface-2); border-radius:18px; padding:1rem 1.1rem;
  border:1px solid transparent;
}
[data-testid="stMetricLabel"]{overflow:visible !important; white-space:normal !important;}
[data-testid="stMetricLabel"] p, [data-testid="stMetricLabel"] div{
  font-size:.74rem !important; color:var(--ink-2) !important;
  font-weight:600 !important;
  white-space:normal !important; overflow:visible !important;
  text-overflow:clip !important; line-height:1.35 !important;
}
[data-testid="stMetricValue"]{
  font-size:1.55rem !important; line-height:1.1 !important;
  letter-spacing:-.02em; color:var(--ink);
  white-space:normal !important; overflow:visible !important;
}
[data-testid="stMetricValue"] > div{overflow:visible !important;}
[data-testid="stMetricDelta"]{font-size:.76rem !important; color:var(--ink-3) !important;}
[data-testid="stMetricDelta"] svg{display:none;}

/* ---------- tables ---------- */
[data-testid="stDataFrame"]{
  border:1px solid var(--line) !important; border-radius:16px !important;
  overflow:hidden; box-shadow:none !important;
}
[data-testid="stTable"] table{font-size:.86rem; border-collapse:collapse;}
[data-testid="stTable"] th{
  color:var(--ink-2) !important; font-weight:600 !important;
  font-size:.78rem !important; background:var(--surface-2) !important;
  border-bottom:1px solid var(--line) !important;
}
[data-testid="stTable"] td{
  border-bottom:1px solid var(--line) !important; color:var(--ink-2);
  vertical-align:top;
}

/* ---------- expander, alerts, divider ---------- */
[data-testid="stExpander"]{
  border:1px solid var(--line) !important; border-radius:16px !important;
  background:var(--surface) !important; box-shadow:var(--shadow-sm);
}
[data-testid="stExpander"] summary{
  padding:.7rem 1.1rem !important; display:flex !important;
  flex-direction:row-reverse; align-items:center; justify-content:flex-end;
  gap:.55rem; list-style:none;
}
[data-testid="stExpander"] summary::-webkit-details-marker{display:none;}
[data-testid="stExpander"] summary > *{position:static !important;}
[data-testid="stExpander"] summary p{font-size:.88rem; color:var(--ink-2);
  margin:0 !important;}
[data-testid="stExpander"] summary svg{color:var(--ink-3) !important;}
[data-testid="stAlertContainer"]{border-radius:16px !important; border:none !important;}
[data-testid="stAlertContainer"][data-baseweb="notification"]{background:var(--hold-bg) !important;}
hr{border-color:var(--line) !important; margin:2rem 0 !important;}

/* ---------- tags ---------- */
.tag{display:inline-block; font-size:.72rem; font-weight:600; padding:2px 10px;
     border-radius:999px; line-height:1.7; white-space:nowrap;}
.t-a,.t-b{color:var(--ok); background:var(--ok-bg);}
.t-c{color:var(--hold); background:var(--hold-bg);}
.t-d{color:var(--under); background:var(--under-bg);}

/* ---------- the moving rail of items ---------- */
.rail{
  overflow:hidden; position:relative; margin:.2rem 0 1.6rem;
  -webkit-mask-image:linear-gradient(90deg,transparent,#000 10%,#000 90%,transparent);
  mask-image:linear-gradient(90deg,transparent,#000 10%,#000 90%,transparent);
}
.rail-track{
  display:flex; gap:10px; width:max-content; padding-block:14px;
  animation:glide 46s linear infinite;
}
@keyframes glide{from{transform:translate3d(0,0,0)} to{transform:translate3d(-50%,0,0)}}
@media (prefers-reduced-motion:reduce){.rail-track{animation:none}}
.chip{
  display:flex; align-items:center; gap:12px; white-space:nowrap;
  padding:10px 18px 10px 13px; border-radius:999px; background:var(--surface);
  border:1px solid var(--line); box-shadow:var(--shadow-sm);
}
.chip .em{font-size:25px; flex:none;}
.chip .nm{font-size:.86rem; font-weight:600; letter-spacing:-.01em; color:var(--ink);}
.chip .pr{font-size:.8rem; color:var(--ink-3); padding-left:11px;
          border-left:1px solid var(--line); font-variant-numeric:tabular-nums;}
.chip .pr.hold{color:var(--hold);}
.chip .pr.under{color:var(--under);}

/* ---------- dim statement band ---------- */
.dim-band{
  background:var(--dim); color:#F4F3F0; border-radius:22px;
  padding:2rem 2.2rem; margin:1.4rem 0 1.6rem;
}
.dim-band .q{font-family:var(--f-display); font-size:1.6rem; line-height:1.2;
             letter-spacing:-.02em; margin:0;}
.dim-band .q em{font-style:italic; color:#A6A59F;}
.dim-band .n{color:#A6A59F; font-size:.9rem; line-height:1.6; margin:.7rem 0 0;}
</style>
"""


def css():
    """Emit the stylesheet as a single unbroken HTML block.

    Streamlit renders st.markdown through a Markdown parser, and a Markdown
    parser ends an HTML block at the first blank line -- which left the rest of
    the stylesheet on the page as text. So blank lines are stripped, and every
    line is left-trimmed to stay clear of the four-space code-block rule.
    """
    block = (CSS + EXTRA).replace("__TOKENS__", TOKENS)
    lines = [line.rstrip() for line in block.splitlines()]
    return "\n".join(line.lstrip() for line in lines if line.strip())


# ------------------------------------------------------------- the rail --
# Line drawings rather than photographs: the item images datawebot returns are
# on retailer domains, and a page that may be shared should not depend on them.
ICONS = {
    "tv": '<rect x="6" y="10" width="36" height="23" rx="1.5"/><path d="M18 39h12M24 33v6"/>',
    "sofa": '<path d="M8 25v11M40 25v11M8 28h32"/><path d="M11 25V17a3 3 0 013-3h20a3 3 0 013 3v8"/><path d="M8 36h32"/>',
    "laptop": '<rect x="11" y="12" width="26" height="18" rx="1.5"/><path d="M6 34h36l-3-4H9z"/>',
    "cooker": '<path d="M11 19h26v15a3 3 0 01-3 3H14a3 3 0 01-3-3z"/><path d="M9 19h30M20 14h8M24 10v4"/>',
    "shoe": '<path d="M7 31c5 0 8-2 11-6s6-9 11-9c3 0 4 2 4 5 0 4 5 4 8 5v5z"/><path d="M7 31h34v4H7z"/>',
    "coffee": '<path d="M13 9h21v12a10.5 10.5 0 01-21 0z"/><path d="M34 13h4a3 3 0 010 6h-4M16 37h15"/>',
    "rug": '<path d="M6 33l9-18h18l9 18z"/><path d="M15 24h18M12 28h24"/>',
    "chair": '<path d="M16 10h12v14H16z"/><path d="M12 27h24M24 27v8"/><path d="M16 39l8-4 8 4"/>',
    "bed": '<path d="M6 32V18M6 24h36v8M42 32v-6a4 4 0 00-4-4H20v10"/><path d="M6 36h36"/><circle cx="13" cy="24" r="3"/>',
    "printer": '<path d="M14 18V9h20v9"/><rect x="8" y="18" width="32" height="13" rx="2"/><path d="M14 31h20v9H14z"/>',
    "camera": '<rect x="6" y="14" width="36" height="22" rx="3"/><circle cx="24" cy="25" r="7"/><path d="M17 14l3-4h8l3 4"/>',
    "fridge": '<rect x="13" y="7" width="22" height="34" rx="2"/><path d="M13 21h22M18 14v4M18 26v5"/>',
    "box": '<path d="M24 8l16 7v18l-16 7-16-7V15z"/><path d="M8 15l16 7 16-7M24 22v18"/>',
    "shirt": '<path d="M18 9l-10 5 3 8 4-2v19h18V20l4 2 3-8-10-5-6 4z"/>',
    "ring": '<circle cx="24" cy="30" r="10"/><path d="M19 21l5-7 5 7"/>',
    "book": '<path d="M24 16c-4-3-9-4-15-4v24c6 0 11 1 15 4 4-3 9-4 15-4V12c-6 0-11 1-15 4z"/><path d="M24 16v24"/>',
    "tool": '<path d="M33 10a9 9 0 00-11 11L10 33a3 3 0 000 4l1 1a3 3 0 004 0l12-12a9 9 0 0011-11l-6 6-5-1-1-5z"/>',
    "ball": '<circle cx="24" cy="24" r="15"/><path d="M24 9c5 6 5 24 0 30M24 9c-5 6-5 24 0 30M9 24h30"/>',
    "plate": '<circle cx="24" cy="24" r="15"/><circle cx="24" cy="24" r="8"/>',
    "lamp": '<path d="M16 22l5-12h6l5 12z"/><path d="M24 22v14M18 40h12"/>',
    "frame": '<rect x="8" y="10" width="32" height="28" rx="2"/><path d="M12 33l8-9 5 6 4-4 7 7"/><circle cx="18" cy="19" r="2.5"/>',
    "music": '<path d="M20 34V12l16-3v22"/><ellipse cx="16" cy="34" rx="4.5" ry="3.5"/><ellipse cx="32" cy="31" rx="4.5" ry="3.5"/>',
    "plant": '<path d="M24 40V22"/><path d="M24 26c-7 0-11-4-11-10 7 0 11 4 11 10zM24 22c7 0 11-4 11-10-7 0-11 4-11 10z"/><path d="M17 40h14"/>',
    "toy": '<rect x="12" y="20" width="24" height="18" rx="3"/><circle cx="18" cy="14" r="4"/><circle cx="30" cy="14" r="4"/>',
    "linen": '<rect x="10" y="13" width="28" height="9" rx="4"/><rect x="10" y="26" width="28" height="9" rx="4"/>',
    "bag": '<path d="M12 18h24l2 21H10z"/><path d="M18 18v-4a6 6 0 0112 0v4"/>',
    "doc": '<path d="M14 8h13l9 9v23H14z"/><path d="M27 8v9h9"/><path d="M19 27h12M19 33h8"/>',
    "home": '<path d="M8 22L24 9l16 13"/><path d="M12 20v18h24V20"/>',
}

# Which drawing suits a row, by the words in its item name.
ICON_WORDS = (
    ("tv", ("television", "tv", "monitor", "plasma", "lcd", "stereo", "audio",
            "entertainment", "entertain", "entertaining", "electronics",
            "electronic")),
    ("phone", ("telephone", "telephones", "phone", "phones", "cordless",
               "headset", "cellular", "answering")),
    ("calculator", ("calculator", "calculators", "adding")),
    ("laptop", ("computer", "computers", "laptop", "desktop", "scanner", "drive",
                "modem", "router", "keyboard", "mouse")),
    ("printer", ("printer", "printers", "fax", "copier")),
    ("camera", ("camera", "cameras", "lens", "camcorder", "projector", "photo",
                "photography")),
    ("fridge", ("refrigerator", "freezer", "washer", "dryer", "dishwasher",
                "appliance", "appliances", "laundry")),
    ("coffee", ("coffee", "espresso", "kettle", "grinder", "juicer", "blender")),
    ("cooker", ("cooker", "pot", "pots", "oven", "grill", "toaster", "fryer",
                "steamer", "processor", "mixer", "maker", "wok", "cookware")),
    ("plate", ("china", "dish", "dishes", "dinnerware", "glassware", "crystal",
               "silver", "flatware", "kitchen", "dining", "tableware")),
    ("bed", ("matress", "mattress", "bed", "bedroom", "bedding", "pillow")),
    ("linen", ("linen", "linens", "towel", "towels", "curtain", "curtains",
               "drape", "drapes", "blanket")),
    ("sofa", ("sofa", "sectional", "couch", "loveseat", "settee", "furniture",
              "living", "lounge", "den", "family")),
    ("chair", ("chair", "chairs", "stool", "ottoman", "bench", "seat",
               "seating", "desk")),
    ("rug", ("rug", "rugs", "carpet", "mat", "flooring")),
    ("shoe", ("shoe", "shoes", "boot", "boots", "sneaker", "sandal")),
    ("dress", ("women", "womens", "ladies", "girls", "dress", "gown",
               "blouse")),
    ("tie", ("men", "mens", "boys", "suit", "suits")),
    ("shirt", ("clothing", "clothes", "apparel", "wardrobe", "coat", "shirt",
               "jacket")),
    ("ring", ("jewelry", "jewellery", "watch", "watches", "ring", "necklace")),
    ("book", ("book", "books", "library", "magazine", "dvd", "cd", "media",
              "record", "records")),
    ("tool", ("tool", "tools", "hardware", "garage", "workshop", "equipment",
              "basement", "shed", "utility")),
    ("ball", ("recreation", "sport", "sports", "exercise", "fitness",
              "outdoor", "camping", "hobby")),
    ("lamp", ("lamp", "lamps", "lighting", "light", "chandelier")),
    ("frame", ("art", "picture", "pictures", "painting", "frame", "decor",
               "decoration", "decorative", "wall", "mirror", "furnishing",
               "furnishings")),
    ("music", ("music", "musical", "instrument", "guitar", "piano", "drum")),
    ("plant", ("garden", "patio", "lawn", "plant", "plants", "yard")),
    ("toy", ("toy", "toys", "game", "games", "child", "children", "baby",
             "kids", "infant", "nursery", "playroom")),
    ("bag", ("personal", "luggage", "purse", "handbag", "suitcase",
             "accessories", "accessory")),
    ("doc", ("office", "stationery", "paper", "document", "documents",
             "supplies", "study")),
    ("home", ("house", "household", "home", "general")),
)


# The line drawings read as inert next to a real product photo, and photos are
# on retailer domains. Emoji sit in the middle: carried by the operating system,
# in colour, and every reader already knows what they mean.
EMOJI = {
    "tv": "\U0001F4FA", "laptop": "\U0001F4BB", "printer": "\U0001F5A8\uFE0F",
    "camera": "\U0001F4F7", "fridge": "\U0001F9CA", "coffee": "\u2615",
    "cooker": "\U0001F373", "plate": "\U0001F37D\uFE0F", "bed": "\U0001F6CF\uFE0F",
    "linen": "\U0001F9FA", "sofa": "\U0001F6CB\uFE0F", "chair": "\U0001FA91",
    "rug": "\U0001F9F6", "shoe": "\U0001F45F", "dress": "\U0001F457",
    "tie": "\U0001F454", "shirt": "\U0001F455", "ring": "\U0001F48D",
    "book": "\U0001F4DA", "tool": "\U0001F527", "ball": "\u26BD",
    "lamp": "\U0001F4A1", "frame": "\U0001F5BC\uFE0F", "music": "\U0001F3B8",
    "plant": "\U0001FAB4", "toy": "\U0001F9F8", "bag": "\U0001F45C",
    "doc": "\U0001F4C4", "home": "\U0001F3E0", "box": "\U0001F4E6",
    "phone": "☎️", "calculator": "🧮",
}

# The drawings stay for anything that still wants a stroke, and the two new
# clothing keys reuse the shirt.
ICONS.setdefault("dress", ICONS["shirt"])
ICONS.setdefault("tie", ICONS["shirt"])
ICONS.setdefault("phone", ICONS["laptop"])
ICONS.setdefault("calculator", ICONS["laptop"])


def _icon_key(item):
    """Which drawing or emoji a piece of text asks for.

    Match on whole words, not substrings: "men" is inside "equipment" and
    "entertainment", and a shirt on the electronics tile is the sort of detail
    a buyer notices first.
    """
    words = set(re.findall(r"[a-z]+", (item or "").lower()))
    if words:
        for name, keys in ICON_WORDS:
            if words & set(keys):
                return name
    return "box"


def emoji_for(item):
    return EMOJI[_icon_key(item)]


def icon_for(item):
    return ICONS[_icon_key(item)]


def chip(item, price_text, state=""):
    return (
        '<div class="chip">'
        '<span class="em">%s</span>'
        '<span class="nm">%s</span>'
        '<span class="pr %s">%s</span></div>'
        % (emoji_for(item), item, state, price_text)
    )


def rail(entries):
    """entries: [(item, price_text, state)] -- duplicated so the loop is seamless."""
    if not entries:
        return ""
    chips = "".join(chip(*e) for e in entries)
    return ('<div class="rail"><div class="rail-track">%s%s</div></div>'
            % (chips, chips))


def window_header(title, meta=""):
    """The title row that goes at the top of a bordered container."""
    return ('<div class="win-h"><span class="ttl">%s</span>'
            '<span class="mt">%s</span></div>' % (title, meta))


def tag(lane):
    return '<span class="tag t-%s">%s</span>' % (lane.lower(), lane)


# --------------------------------------------------------------------------
# A second stylesheet: the pieces that carry the page's density -- the moving
# hero, the price-band meter, the lane bar, the category cards and the ticker.
# Kept apart from CSS above so the base theme stays readable.
# --------------------------------------------------------------------------
EXTRA = """
<style>
/* ---------- hero: drifting colour behind the headline ---------- */
.hero{position:relative; overflow:hidden; border-radius:28px;
  border:1px solid var(--line); background:var(--surface);
  box-shadow:var(--shadow-lg); padding:2.3rem 2.3rem 2rem; margin:.1rem 0 1.1rem;}
.hero-bg{position:absolute; inset:0; z-index:0;}
.hero-bg::after{content:""; position:absolute; inset:0;
  background-image:linear-gradient(var(--line-2) 1px,transparent 1px),
                   linear-gradient(90deg,var(--line-2) 1px,transparent 1px);
  background-size:32px 32px; opacity:.5;
  -webkit-mask-image:radial-gradient(120% 95% at 12% 0%,#000 22%,transparent 70%);
  mask-image:radial-gradient(120% 95% at 12% 0%,#000 22%,transparent 70%);}
.blob{position:absolute; border-radius:50%; filter:blur(62px); opacity:.4;
  mix-blend-mode:multiply; will-change:transform;}
.b1{width:430px; height:430px; background:#DCCCA6; left:-110px; top:-180px;
    animation:float1 23s ease-in-out infinite alternate;}
.b2{width:360px; height:360px; background:#CBA79C; right:6%; top:-150px;
    animation:float2 29s ease-in-out infinite alternate;}
.b3{width:330px; height:330px; background:#AFC6B6; right:28%; bottom:-210px;
    animation:float3 26s ease-in-out infinite alternate;}
@keyframes float1{to{transform:translate(110px,70px) scale(1.18)}}
@keyframes float2{to{transform:translate(-90px,90px) scale(1.1)}}
@keyframes float3{to{transform:translate(70px,-70px) scale(1.22)}}
.hero-in{position:relative; z-index:1; display:flex; gap:1.6rem; align-items:center;}
.hero-copy{flex:1 1 58%; min-width:0;}
.hero-art{flex:0 0 330px; max-width:46%;}
.hero-art svg{width:100%; height:auto; display:block;}
.hero-k{display:inline-flex; align-items:center; gap:.5rem; font-size:.75rem;
  letter-spacing:.07em; text-transform:uppercase; color:var(--ink-2);
  font-weight:600;
  margin-bottom:.8rem;}
@media (max-width:900px){.hero-art{display:none}}

/* the little live dot */
.pulse{width:7px; height:7px; border-radius:50%; background:var(--ok);
  display:inline-block; position:relative; flex:none;}
.pulse::after{content:""; position:absolute; inset:-5px; border-radius:50%;
  border:1px solid var(--ok); animation:ping 2.2s ease-out infinite;}
@keyframes ping{from{transform:scale(.55); opacity:.9} to{transform:scale(1.6); opacity:0}}

/* ---------- the hero drawing ---------- */
.cq{animation:blink 3.4s ease-in-out infinite;}
.arrow{stroke-dasharray:5 5; animation:march 1.1s linear infinite;}
@keyframes blink{0%,100%{opacity:.3} 50%{opacity:1}}
@keyframes march{to{stroke-dashoffset:-20}}
.tg{transform-box:fill-box; transform-origin:center;
    animation:pop 7s ease-in-out infinite;}
@keyframes pop{0%,86%,100%{transform:translateY(0)} 92%{transform:translateY(-5px)}}
.tx{font-family:var(--f-display); font-size:19px; fill:var(--ink);}
.tx.u{fill:var(--under); font-size:14px;}
.tl{font-family:var(--f-body); font-size:8.5px; letter-spacing:.08em;
    fill:var(--ink-3); text-transform:uppercase;}

/* ---------- dense fact strip ---------- */
.strip{display:flex; flex-wrap:wrap; border:1px solid var(--line);
  border-radius:18px; background:var(--surface); overflow:hidden;
  box-shadow:var(--shadow-sm); margin:.1rem 0 1.1rem;}
.strip > div{flex:1 1 140px; padding:.8rem 1.05rem;
  border-right:1px solid var(--line); min-width:0;}
.strip > div:last-child{border-right:none;}
.strip .k{font-size:.69rem; letter-spacing:.07em; text-transform:uppercase;
  color:var(--ink-2); font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.strip .v{font-size:1.52rem; line-height:1.15;
  color:var(--ink); margin-top:.1rem; letter-spacing:-.02em;}
.strip .v.under{color:var(--under);} .strip .v.ok{color:var(--ok);}
.strip .v.hold{color:var(--hold);}
.strip .n{font-size:.74rem; color:var(--ink-3); margin-top:.15rem;
  font-weight:500;}

/* ---------- lane bar ---------- */
.stack{display:flex; height:17px; border-radius:999px; overflow:hidden;
  background:var(--surface-2); border:1px solid var(--line);}
.stack span{display:block; height:100%; transition:filter .18s;}
.stack span:hover{filter:brightness(1.14);}
.s-a{background:#3F6B4F;} .s-b{background:#7E9E88;} .s-c{background:#C9A862;}
.s-d{background:#D9D8D3;}
.stack-k{display:flex; gap:1.15rem; flex-wrap:wrap; margin:.55rem 0 .2rem;}
.stack-k .kk{font-size:.77rem; color:var(--ink-2); font-weight:500; display:inline-flex;
  align-items:center;}
.stack-k i{width:9px; height:9px; border-radius:3px; display:inline-block;
  margin-right:.42rem;}

/* ---------- price-band meter ---------- */
.meter{position:relative; height:62px; margin:1.2rem 0 .4rem;}
.meter .track{position:absolute; top:30px; left:0; right:0; height:7px;
  border-radius:999px; background:var(--surface-3);}
.meter .fill{position:absolute; top:30px; left:0; height:7px; border-radius:999px;
  background:linear-gradient(90deg,#D4E2D8,var(--ok)); transform-origin:left;
  animation:sweep .85s cubic-bezier(.2,.8,.2,1) both;}
.meter .pin{position:absolute; top:18px; width:2px; height:31px;
  background:var(--ink);}
.meter .pin b{position:absolute; top:-20px; left:50%; transform:translateX(-50%);
  font-size:.76rem; font-weight:600; white-space:nowrap; color:var(--ink);}
.meter .pin.own{background:var(--under);}
.meter .pin.own b{color:var(--under); top:auto; bottom:-21px;}
.meter .end{position:absolute; top:44px; font-size:.73rem;
  color:var(--ink-3);}
@keyframes sweep{from{transform:scaleX(0)}}

/* ---------- category cards ---------- */
.cats{display:grid; grid-template-columns:repeat(auto-fill,minmax(182px,1fr));
  gap:9px; margin:.2rem 0 1rem;}
.cat{border:1px solid var(--line); border-radius:16px; background:var(--surface);
  padding:.75rem .85rem; box-shadow:var(--shadow-sm);
  transition:transform .18s ease, box-shadow .18s ease, border-color .18s;}
.cat:hover{transform:translateY(-3px); box-shadow:var(--shadow-lg);}
.cat.on{border-color:var(--ink);}
.cat .nm{font-size:.82rem; font-weight:600; color:var(--ink); white-space:nowrap;
  overflow:hidden; text-overflow:ellipsis;}
.cat .vv{font-size:1.2rem; color:var(--ink);
  line-height:1.2; margin-top:.1rem;}
.cat .mt{font-size:.71rem; color:var(--ink-3);}
.cat .bar{height:5px; border-radius:999px; background:var(--surface-3);
  margin-top:.5rem; overflow:hidden;}
.cat .bar i{display:block; height:100%; border-radius:999px; background:var(--ink);
  opacity:.72; transform-origin:left; animation:sweep .9s ease-out both;}

/* ---------- horizontal bars ---------- */
.hbars{display:flex; flex-direction:column; gap:.4rem; margin:.3rem 0 .6rem;}
.hb{display:grid; grid-template-columns:minmax(90px,170px) 1fr 92px; gap:.75rem;
  align-items:center; font-size:.8rem;}
.hb .l{color:var(--ink-2); white-space:nowrap; overflow:hidden;
  text-overflow:ellipsis;}
.hb .t{height:13px; border-radius:5px; background:var(--surface-2); overflow:hidden;}
.hb .t i{display:block; height:100%; border-radius:5px; background:var(--ink);
  opacity:.78; transform-origin:left; animation:sweep .9s ease-out both;}
.hb .t i.u{background:var(--under); opacity:.6;}
.hb .v{text-align:right; color:var(--ink); font-variant-numeric:tabular-nums;}

/* ---------- how it works ---------- */
.steps{display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr));
  gap:0; border:1px solid var(--line); border-radius:18px; overflow:hidden;
  background:var(--surface); box-shadow:var(--shadow-sm); margin:.1rem 0 1.1rem;}
.steps > div{padding:1rem 1.15rem; border-right:1px solid var(--line);}
.steps > div:last-child{border-right:none;}
.steps .no{font-size:1.15rem; color:var(--ink-3);}
.steps .ti{font-size:.92rem; font-weight:600; color:var(--ink); margin-top:.1rem;}
.steps .tx2{font-size:.78rem; color:var(--ink-3); line-height:1.5; margin-top:.25rem;}

/* ---------- proof cards ---------- */
.cards3{display:grid; grid-template-columns:repeat(auto-fit,minmax(248px,1fr));
  gap:11px; margin:.2rem 0 1.2rem;}
.pc{border:1px solid var(--line); border-radius:20px; background:var(--surface);
  padding:1.15rem 1.25rem; box-shadow:var(--shadow-sm);
  transition:transform .18s ease, box-shadow .18s ease;}
.pc:hover{transform:translateY(-3px); box-shadow:var(--shadow-lg);}
.pc .kick{font-size:.69rem; letter-spacing:.08em; text-transform:uppercase;
  color:var(--ink-2); font-weight:600;}
.pc .big{font-size:1.95rem; line-height:1.1;
  color:var(--ink); margin:.3rem 0 .45rem; letter-spacing:-.025em;}
.pc .big.under{color:var(--under);} .pc .big.ok{color:var(--ok);}
.pc .tx2{font-size:.81rem; color:var(--ink-2); line-height:1.55;}

/* ---------- rails: pause on hover, and a slower reverse lane ---------- */
.rail-track:hover{animation-play-state:paused;}
.rail.rev .rail-track{animation-duration:66s; animation-direction:reverse;}
.chip{transition:transform .18s ease, box-shadow .18s ease;}
.chip:hover{transform:translateY(-3px); box-shadow:var(--shadow-lg);}
.chip:hover .em{animation:jig .55s ease both;}
.chip.plain{padding:7px 15px; gap:0;}
.chip.plain .em{display:none;}
.chip.plain .nm{font-size:.8rem; font-weight:400; color:var(--ink-2);}

/* ---------- ticker inside the dim band ---------- */
.tick{overflow:hidden; margin-top:1.1rem; padding-top:.9rem;
  border-top:1px solid rgba(255,255,255,.12);
  -webkit-mask-image:linear-gradient(90deg,transparent,#000 6%,#000 94%,transparent);
  mask-image:linear-gradient(90deg,transparent,#000 6%,#000 94%,transparent);}
.tick-t{display:flex; gap:2.4rem; width:max-content; font-size:.82rem;
  color:#A6A59F; animation:glide 44s linear infinite;}
.tick-t b{color:#F4F3F0; font-weight:600;}

/* ---------- the running light ----------
   Not a colour cycle: one warm light travels the strip left to right, each
   figure flares as it passes, and a second light turns around the border.
   The palette is the page's own sand, clay and sage. */
@property --a{syntax:"<angle>"; inherits:false; initial-value:0deg;}
@keyframes turn{to{--a:360deg}}
@keyframes sheen{from{background-position:-60% 0} to{background-position:160% 0}}
@keyframes lamp{0%,42%,58%,100%{text-shadow:none; transform:translateY(0)}
  50%{text-shadow:0 0 18px rgba(214,166,148,.75); transform:translateY(-1.5px)}}

.strip{position:relative; border:1.5px solid transparent;
  background:linear-gradient(var(--surface),var(--surface)) padding-box,
    conic-gradient(from var(--a), var(--line-2) 0deg 196deg, var(--lamp-1) 236deg,
      var(--lamp-2) 258deg, var(--lamp-3) 282deg, var(--line-2) 322deg 360deg)
    border-box;
  box-shadow:var(--shadow-md); animation:turn 4.5s linear infinite;}
.strip::after{content:""; position:absolute; inset:0; border-radius:inherit;
  pointer-events:none; background-size:220% 100%; background-repeat:no-repeat;
  background-image:linear-gradient(100deg, transparent 38%,
    rgba(226,207,164,.30) 47%, rgba(214,166,148,.26) 53%, transparent 62%);
  animation:sheen 3.4s linear infinite;}
.strip .v{animation:lamp 3.4s linear infinite; will-change:transform;}
.strip > div{transition:background .25s ease;}
.strip > div:hover{background:var(--surface-2);}
@media (prefers-reduced-motion:reduce){
  .strip, .strip::after, .strip .v{animation:none}}

/* ---------- every box of this kind sits higher off the page ---------- */
.steps, .pc, .cat, .cats .cat,
[data-testid="stExpander"], [data-testid="stDataFrame"]{
  border-color:var(--line-2) !important;}
.steps, [data-testid="stExpander"]{box-shadow:var(--shadow-md) !important;}
.pc, .cat{box-shadow:var(--shadow-md);}
.pc:hover, .cat:hover{box-shadow:var(--shadow-lg);}
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div > [data-testid="stVerticalBlock"]){
  border-color:var(--line-2) !important; box-shadow:var(--shadow-lg);}

/* ---------- interactive icon tiles ----------
   Hover is the only interaction, so it has to pay: the line drawing redraws
   itself, the card lifts, and a dark panel gives the row counts behind it. */
.tiles{display:grid; grid-template-columns:repeat(auto-fill,minmax(116px,1fr));
  gap:9px; margin:.2rem 0 1.1rem;}
/* No card around these. The drawing, the figure and the name are enough, and
   twelve outlined boxes in a row fought with every other box on the page. */
.tile{position:relative; border:none; background:transparent; box-shadow:none;
  border-radius:18px; padding:.85rem .5rem .7rem; text-align:center;
  transition:transform .2s ease;}
.tile:hover{transform:translateY(-5px); z-index:30;}
.em{font-family:"Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",
  "Twemoji Mozilla",sans-serif !important; font-weight:400 !important;
  line-height:1; display:inline-block; font-variant-emoji:emoji;}
.tile .em{font-size:42px; transition:transform .25s cubic-bezier(.2,1.4,.4,1);}
.tile:hover .em{animation:jig .55s ease both;}
.tile:hover .nm{color:var(--ink);}
@keyframes jig{
  0%{transform:scale(1) rotate(0)} 35%{transform:scale(1.3) rotate(-11deg)}
  65%{transform:scale(1.22) rotate(8deg)} 100%{transform:scale(1.2) rotate(0)}}
.tile .nm{font-size:.78rem; color:var(--ink-2); font-weight:600;
  transition:color .2s ease;
  margin-top:.25rem;
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
.tile .ct{font-size:1.16rem; margin-top:.4rem; color:var(--ink);
  line-height:1.2;}

.pop{position:absolute; left:50%; bottom:calc(100% + 10px); width:214px;
  transform:translateX(-50%) translateY(7px); background:var(--dim);
  color:#C9C8C3; border-radius:15px; padding:.72rem .85rem; font-size:.75rem;
  line-height:1.5; text-align:left; opacity:0; pointer-events:none; z-index:60;
  box-shadow:var(--shadow-lg); transition:opacity .18s ease, transform .18s ease;}
.tile:hover .pop{opacity:1; transform:translateX(-50%) translateY(0);}
.pop b{color:#FFFFFF; font-weight:600;}
.pop .r{display:flex; justify-content:space-between; gap:.6rem;
  border-top:1px solid rgba(255,255,255,.12); margin-top:.45rem; padding-top:.4rem;}
.pop::after{content:""; position:absolute; top:100%; left:50%; margin-left:-6px;
  border:6px solid transparent; border-top-color:var(--dim);}

/* ---------- the document language ----------
   ProofPrice sells evidence, so the page is dressed as one: ruled paper under
   the headline, a stamp on every lane, a seal that states what a figure was
   read from, and the word the product is named for behind the statement. */
.hero-bg::before{content:""; position:absolute; inset:0;
  background-image:repeating-linear-gradient(180deg, transparent 0 31px,
    rgba(20,20,20,.045) 31px 32px);
  -webkit-mask-image:linear-gradient(90deg,#000 0 42%,transparent 72%);
  mask-image:linear-gradient(90deg,#000 0 42%,transparent 72%);}

.seal{position:absolute; right:-4px; top:-10px; width:94px; height:94px;
  border-radius:50%; border:1.5px dashed var(--under); color:var(--under);
  display:flex; flex-direction:column; align-items:center; justify-content:center;
  text-align:center; transform:rotate(-9deg); padding:8px; z-index:5;
  background:rgba(251,241,239,.78);}
.seal::after{content:""; position:absolute; inset:5px; border-radius:50%;
  border:1px solid currentColor; opacity:.3;}
.seal b{font-family:var(--f-num); font-weight:800; font-size:1.02rem;
  line-height:1; letter-spacing:-.02em;}
.seal span{font-size:.54rem; letter-spacing:.13em; text-transform:uppercase;
  line-height:1.35; margin-top:4px; font-weight:600;}
.seal.ok{border-color:var(--ok); color:var(--ok); background:rgba(240,245,241,.8);}
.win-h{position:relative;}
/* The stamp is a sibling of the header row, not a child, so the header is
   matched through the sibling and its meta text pulled clear. */
.win-h:has(+ .seal) .mt{padding-right:106px;}
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div > [data-testid="stVerticalBlock"]){
  position:relative;}

/* lane marks read as stamps, not labels */
.tag{border:1.3px solid currentColor; text-transform:uppercase;
  letter-spacing:.1em; padding:2px 9px 1px; background:transparent !important;}

.dim-band{position:relative; overflow:hidden;}
.dim-band::before{content:""; position:absolute; inset:0;
  background-image:repeating-linear-gradient(180deg, transparent 0 27px,
    rgba(255,255,255,.045) 27px 28px); pointer-events:none;}
.dim-band::after{content:"PROOF"; position:absolute; right:-10px; bottom:-26px;
  font-family:var(--f-num); font-weight:800; font-size:7rem; line-height:1;
  letter-spacing:-.04em; color:transparent; -webkit-text-stroke:1.5px rgba(255,255,255,.085);
  pointer-events:none;}
.dim-band .q, .dim-band .n, .dim-band .tick{position:relative; z-index:1;}

/* the line that says where everything on a screen came from */
.prov{display:flex; align-items:flex-start; gap:.55rem; font-size:.79rem;
  color:var(--ink-3); margin:.7rem 0 .2rem; font-weight:500;}
.prov svg{width:15px; height:15px; flex:none; margin-top:1px; stroke:var(--ok);
  stroke-width:2; fill:none; stroke-linecap:round; stroke-linejoin:round;}

/* ---------- pills: the picker, with no menu to open ----------
   A dropdown hides the options and costs a click. Three choices fit on the
   page, so they stay on the page. Streamlit marks these with data-variant and
   data-selected; the class names next to them are emotion hashes that change
   between versions, so nothing here depends on one. */
button[data-variant="pills"], [data-testid="stButtonGroup"] button{
  border-radius:16px !important; border:1.3px solid var(--line-2) !important;
  background:var(--surface) !important; box-shadow:var(--shadow-sm) !important;
  font-weight:600 !important; padding:.5rem .9rem !important;
  margin:0 .32rem .42rem 0 !important;
  transition:transform .2s cubic-bezier(.2,1.5,.4,1), box-shadow .2s ease,
             border-color .2s ease, background .2s ease !important;
}
button[data-variant="pills"] *, [data-testid="stButtonGroup"] button *{
  color:var(--ink) !important; -webkit-text-fill-color:var(--ink) !important;
  font-weight:600 !important; font-size:.82rem !important;}
button[data-variant="pills"]:hover, [data-testid="stButtonGroup"] button:hover{
  transform:translateY(-4px) rotate(-1.1deg) !important;
  box-shadow:var(--shadow-lg) !important; border-color:var(--ink) !important;}
button[data-variant="pills"]:active{transform:translateY(-1px) scale(.97) !important;}
button[data-variant="pills"][data-selected="true"],
button[data-variant="pills"][aria-checked="true"],
[data-testid="stButtonGroup"] button[data-selected="true"]{
  background:var(--ink) !important; border-color:var(--ink) !important;
  box-shadow:var(--shadow-md) !important;}
button[data-variant="pills"][data-selected="true"] *,
button[data-variant="pills"][aria-checked="true"] *,
[data-testid="stButtonGroup"] button[data-selected="true"] *{
  color:#FFFFFF !important; -webkit-text-fill-color:#FFFFFF !important;}
/* the emoji in a pill label is its own line; give it room and a reaction */
button[data-variant="pills"] span[data-testid="stIconEmoji"],
button[data-variant="pills"] [class*="emoji"]{
  font-size:1.15rem !important; display:block; line-height:1.2;
  transition:transform .25s cubic-bezier(.2,1.5,.4,1);}
button[data-variant="pills"]:hover span[data-testid="stIconEmoji"]{
  transform:scale(1.25) rotate(-8deg);}

/* ---------- the column map ---------- */
.maps{display:flex; flex-wrap:wrap; gap:7px; margin:.6rem 0 .2rem;}
.map{display:inline-flex; align-items:baseline; gap:.45rem; font-size:.78rem;
  border:1px solid var(--line-2); border-radius:999px; padding:.3rem .78rem;
  background:var(--surface-2); color:var(--ink-2);}
.map b{color:var(--ink); font-weight:600;}
/* the arrow is in the markup, not a pseudo-element: a text node between two
   flex items cannot be re-ordered around one. */
.map i{font-style:normal; color:var(--ink-3);}

/* ---------- source marks ---------- */
.srcs-row{display:flex; flex-wrap:wrap; gap:7px; margin:.5rem 0 .2rem;}
.src{display:inline-flex; align-items:center; gap:.45rem; font-size:.78rem;
  border:1px solid var(--line-2); border-radius:999px; padding:.22rem .7rem .22rem .25rem;
  background:var(--surface); box-shadow:var(--shadow-sm);
  transition:transform .18s ease, box-shadow .18s ease, border-color .18s ease;}
.src:hover{transform:translateY(-3px); box-shadow:var(--shadow-md);
  border-color:var(--c);}
.src i{width:20px; height:20px; border-radius:7px; background:var(--c);
  color:#fff; font-style:normal; font-weight:700; font-size:.72rem;
  display:inline-flex; align-items:center; justify-content:center; flex:none;}
.src b{font-weight:600; color:var(--ink);}
.src .n{color:var(--ink-3); font-variant-numeric:tabular-nums; font-size:.73rem;
  padding-left:.35rem; border-left:1px solid var(--line);}

/* ---------- tabs ---------- */
[data-baseweb="tab-list"]{gap:.25rem; border-bottom:1px solid var(--line) !important;
  background:transparent !important;}
[data-baseweb="tab"]{background:transparent !important;}
[data-baseweb="tab"] p{font-size:.86rem !important; color:var(--ink-3) !important;}
[data-baseweb="tab"][aria-selected="true"] p{color:var(--ink) !important;
  font-weight:500 !important;}
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"]{
  background:var(--ink) !important;}
</style>
"""


# ------------------------------------------------------- hero drawing --
def _hero_art():
    """A sheet of unknown prices on the left, three answers on the right.

    Drawn rather than photographed, and animated so the page has something
    moving in it: the empty cells blink, the arrow marches, the tags lift.
    The third tag is a refusal, because that is the product's whole point.
    """
    rows = []
    for i in range(8):
        y = 60 + i * 21
        rows.append('<rect x="18" y="%d" width="62" height="7" rx="3.5" '
                    'fill="#E8E8E5"/>' % y)
        rows.append('<rect x="92" y="%d" width="44" height="7" rx="3.5" '
                    'fill="#DAD9D5" class="cq" style="animation-delay:%.1fs"/>'
                    % (y, i * 0.32))
    tags = []
    for n, (y, label, value, cls) in enumerate([
            (34, "like-kind", "$2,399", ""),
            (100, "like-kind", "$9,299", ""),
            (166, "no basis", "cannot assess", "u")]):
        dash = ' stroke-dasharray="4 4"' if cls else ""
        tags.append(
            '<g class="tg" style="animation-delay:%.1fs">'
            '<rect x="202" y="%d" width="124" height="50" rx="14" fill="#fff" '
            'stroke="#E8E8E5"%s/>'
            '<circle cx="216" cy="%d" r="4" fill="#DAD9D5"/>'
            '<text x="230" y="%d" class="tl">%s</text>'
            '<text x="230" y="%d" class="tx %s">%s</text></g>'
            % (n * 2.1, y, dash, y + 25, y + 19, label, y + 39, cls, value))
    return (
        '<div class="hero-art"><svg viewBox="0 0 330 240" fill="none" '
        'stroke-linecap="round">'
        '<rect x="6" y="16" width="146" height="212" rx="12" fill="#fff" '
        'stroke="#E8E8E5"/>'
        '<path d="M6 28a12 12 0 0112-12h122a12 12 0 0112 12v18H6z" fill="#F4F4F2"/>'
        '<path d="M6 46h146" stroke="#E8E8E5"/>'
        '<circle cx="20" cy="31" r="3" fill="#9A9A96"/>'
        '<circle cx="30" cy="31" r="3" fill="#DAD9D5"/>'
        '<circle cx="40" cy="31" r="3" fill="#DAD9D5"/>'
        + "".join(rows) +
        '<path class="arrow" d="M160 122h30" stroke="#141414" stroke-width="1.6"/>'
        '<path d="M188 117l6 5-6 5" stroke="#141414" stroke-width="1.6"/>'
        + "".join(tags) + '</svg></div>')


HERO_ART = _hero_art()


def hero(title, lead, kicker=None, art=True):
    """The headline block, with drifting colour behind it."""
    kick = ('<div class="hero-k"><span class="pulse"></span>%s</div>' % kicker
            if kicker else "")
    return (
        '<div class="hero"><div class="hero-bg"><span class="blob b1"></span>'
        '<span class="blob b2"></span><span class="blob b3"></span></div>'
        '<div class="hero-in"><div class="hero-copy">%s<h1>%s</h1>'
        '<p class="lead" style="margin-top:.85rem">%s</p></div>%s</div></div>'
        % (kick, title, lead, HERO_ART if art else ""))


# ------------------------------------------------------------- pieces --
def _m(value):
    return "—" if value is None else "$" + format(round(value), ",")


SHEEN_SECONDS = 3.4


def strip(cells):
    """cells: [(label, value, note, cls)] -- one hairlined row of facts.

    The light crosses the whole strip in SHEEN_SECONDS, so each figure's flare
    is delayed to the moment the light is over it: a negative delay starts the
    animation part-way through, which is what lines them up.
    """
    out = []
    total = max(1, len(cells))
    for i, (label, value, note, cls) in enumerate(cells):
        when = SHEEN_SECONDS * (i + 0.5) / total - SHEEN_SECONDS / 2
        out.append('<div><div class="k">%s</div>'
                   '<div class="v %s" style="animation-delay:%.2fs">%s</div>'
                   '<div class="n">%s</div></div>'
                   % (label, cls, when, value, note))
    return '<div class="strip">%s</div>' % "".join(out)


def stack(parts):
    """parts: [(label, count, lane)] -- the lane mix as one bar plus a key."""
    total = float(sum(max(c, 0) for _, c, _ in parts)) or 1.0
    segs = "".join(
        '<span class="s-%s" style="flex:%.5f" title="%s"></span>'
        % (lane.lower(), count / total, label)
        for label, count, lane in parts if count > 0)
    keys = "".join('<span class="kk"><i class="s-%s"></i>%s</span>'
                   % (lane.lower(), label) for label, _, lane in parts)
    return ('<div class="stack">%s</div><div class="stack-k">%s</div>'
            % (segs, keys))


def meter(low, high, placed, own=None):
    """Where inside the real comparable range this row was placed.

    The claimant's own figure is pinned underneath, so the gap between the two
    is the thing you look at rather than a number you have to trust.
    """
    low, high = float(low), float(high)
    span = (high - low) or 1.0

    def pos(value):
        return max(0.0, min(100.0, (float(value) - low) / span * 100.0))

    parts = ['<div class="meter"><div class="track"></div>']
    parts.append('<div class="fill" style="width:%.1f%%"></div>' % pos(placed))
    parts.append('<div class="pin" style="left:%.1f%%"><b>%s</b></div>'
                 % (pos(placed), _m(placed)))
    if own:
        over = " →" if float(own) > high else ("← " if float(own) < low else "")
        label = (over + _m(own)) if over.startswith("←") else (_m(own) + over)
        parts.append('<div class="pin own" style="left:%.1f%%"><b>claimant %s</b>'
                     '</div>' % (pos(own), label))
    parts.append('<span class="end" style="left:0">%s</span>' % _m(low))
    parts.append('<span class="end" style="right:0">%s</span></div>' % _m(high))
    return "".join(parts)


def cat_cards(items):
    """items: [(name, rows, value, fraction, picked)]"""
    out = []
    for name, rows, value, frac, picked in items:
        out.append('<div class="cat%s"><div class="nm">%s</div>'
                   '<div class="vv">%s</div><div class="mt">%s rows</div>'
                   '<div class="bar"><i style="width:%.0f%%"></i></div></div>'
                   % (" on" if picked else "", name, _m(value),
                      format(rows, ","), max(3.0, frac * 100)))
    return '<div class="cats">%s</div>' % "".join(out)


def hbars(items, under=False):
    """items: [(label, value, fraction)] -- a plain bar chart, no library."""
    out = []
    for label, value, frac in items:
        out.append('<div class="hb"><span class="l">%s</span>'
                   '<span class="t"><i class="%s" style="width:%.0f%%"></i></span>'
                   '<span class="v">%s</span></div>'
                   % (label, "u" if under else "", max(1.0, frac * 100), value))
    return '<div class="hbars">%s</div>' % "".join(out)


def steps(items):
    """items: [(number, title, text)]"""
    out = ['<div><div class="no">%s</div><div class="ti">%s</div>'
           '<div class="tx2">%s</div></div>' % i for i in items]
    return '<div class="steps">%s</div>' % "".join(out)


def proof_cards(items):
    """items: [(kicker, big number, class, text)] -- the rules, with evidence."""
    out = ['<div class="pc"><div class="kick">%s</div>'
           '<div class="big %s">%s</div><div class="tx2">%s</div></div>'
           % (kick, cls, big, text) for kick, big, cls, text in items]
    return '<div class="cards3">%s</div>' % "".join(out)


def ticker(bits):
    """One scrolling line of facts, doubled so the loop is seamless."""
    run = "".join("<span>%s</span>" % b for b in bits)
    return '<div class="tick"><div class="tick-t">%s%s</div></div>' % (run, run)


def dim_band(quote_html, note_html, bits=None):
    return ('<div class="dim-band"><p class="q">%s</p><p class="n">%s</p>%s</div>'
            % (quote_html, note_html, ticker(bits) if bits else ""))


def icon_tiles(items):
    """items: [(label, icon_key, headline, [(k, v), ...])]

    icon_key is matched the same way the rail matches a row, so a tile and a
    chip for the same category always carry the same drawing.
    """
    out = []
    for label, icon_key, headline, lines in items:
        rows = "".join('<div class="r"><span>%s</span><b>%s</b></div>' % kv
                       for kv in lines)
        out.append(
            '<div class="tile%s">'
            '<span class="em">%s</span>'
            '<div class="ct">%s</div><div class="nm">%s</div>'
            '<div class="pop"><b>%s</b>%s</div></div>'
            % (" has" if headline not in ("0", "\u2014") else "",
               emoji_for(icon_key), headline, label, label, rows))
    return '<div class="tiles">%s</div>' % "".join(out)


def seal(big, lines, ok=False):
    """The round mark that states what a figure rests on.

    It carries a real count and a real date. A seal over a number nobody
    checked would be the one piece of decoration this product cannot afford.
    """
    return ('<div class="seal%s"><b>%s</b><span>%s</span></div>'
            % (" ok" if ok else "", big, lines))


def provenance(text):
    """One line under a screen saying where its figures came from."""
    return ('<div class="prov"><svg viewBox="0 0 24 24">'
            '<path d="M20 6L9 17l-5-5"/></svg><span>%s</span></div>' % text)


# --------------------------------------------------------- source marks --
# Shops are named with their own colour so a reader sees at a glance where a
# figure came from. These are wordmarks we draw, not logo files we copied:
# nothing is hotlinked from a retailer's servers, nothing implies a tie to
# them. 264 different shops turned up across the sample claims, so anything
# unlisted falls back to a neutral mark rather than a wrong one.
SHOP_COLOURS = {
    "amazon": "#FF9900", "walmart": "#0071CE", "ebay": "#E53238",
    "target": "#CC0000", "best buy": "#0046BE", "macy's": "#E21A2C",
    "home depot": "#F96302", "lowe's": "#004990", "wayfair": "#7F187F",
    "costco": "#E31837", "newegg.com": "#E87511", "etsy": "#F56400",
    "west elm": "#4A4A4A", "pottery barn": "#5B4A3F", "crate & barrel": "#000000",
    "williams-sonoma": "#5E8C31", "anthropologie": "#A0522D",
    "chairish": "#C9553D", "1stdibs.com": "#111111", "ruby lane": "#9B1B30",
    "liveauctioneers": "#1F3A5F", "reverb": "#F5756C",
    "musicians friend": "#C8102E", "vintage king audio": "#2E3192",
    "sweetwater": "#1A4C8B", "guitar center": "#D2232A",
    "ashley": "#1B4D3E", "joybird": "#E4572E", "castlery": "#8C6A4A",
    "room&board": "#355E3B", "serena & lily": "#2F5D8A",
    "maiden home": "#4F6D7A", "soho home": "#33302E", "burrow": "#2A6E5A",
    "interior define": "#6B4F8A", "lulu and georgia": "#B07D62",
    "povison": "#6E7F80", "dreamsofa.com": "#7A6A5A",
    "all-clad": "#7B7B7B", "merrell.com": "#3C5A3C", "yoox.com": "#111111",
    "sneakers.com": "#222222", "tiktok shop": "#FE2C55", "mercari": "#E60012",
    "whole latte love": "#6F4E37", "seattle coffee gear": "#3B2314",
    "de'longhi": "#0C2340", "geartree": "#2F6F4E", "thebs": "#1A1A1A",
}

NEUTRAL_MARK = "#6B6B68"


def shop_colour(name):
    key = (name or "").split(" - ")[0].strip().lower()
    return SHOP_COLOURS.get(key, NEUTRAL_MARK)


def shop_mark(name, count=None):
    """One shop, named in its own colour, with how many listings it gave."""
    clean = (name or "").split(" - ")[0].strip() or "unknown shop"
    letter = next((c for c in clean if c.isalnum()), "?").upper()
    tail = ('<span class="n">%d</span>' % count) if count else ""
    return ('<span class="src" style="--c:%s">'
            '<i>%s</i><b>%s</b>%s</span>'
            % (shop_colour(clean), letter, clean, tail))


def source_marks(shops, note=True):
    """shops: [(name, count)] -- where the prices on this screen came from."""
    if not shops:
        return ""
    marks = "".join(shop_mark(n, c) for n, c in shops)
    tail = ('<p class="sub" style="margin:.5rem 0 0">Shops are named because '
            'the listings were found there. No affiliation is implied.</p>'
            if note else "")
    return '<div class="srcs-row">%s</div>%s' % (marks, tail)
