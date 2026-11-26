"""GECO Content Studio - Solution 10: Generative-AI content for marketing and sales.

Run with:  streamlit run app.py
"""
from pathlib import Path

import streamlit as st

import brand
import llm
import prompts
import storage
from config import key_status
from images import generate_image
from llm import PROVIDERS, LLMError, generate
from publish import post_to_discord, post_to_telegram, send_email, split_subject

# Logo: put your company logo at assets/logo.png (and optionally a square
# assets/logo_icon.png for the browser tab). If the files are missing, an icon is used instead.
ASSETS = Path(__file__).parent / "assets"
LOGO = ASSETS / "logo.png"
LOGO_ICON = ASSETS / "logo_icon.png"
TAB_ICON = str(LOGO_ICON) if LOGO_ICON.exists() else (str(LOGO) if LOGO.exists() else ":material/campaign:")

st.set_page_config(page_title="GECO Content Studio", page_icon=TAB_ICON, layout="wide")
if LOGO.exists():
    st.logo(str(LOGO), size="large", icon_image=str(LOGO_ICON) if LOGO_ICON.exists() else None)

# Custom colours and button animation (see assets/style.css)
STYLE = ASSETS / "style.css"
if STYLE.exists():
    st.markdown(f"<style>{STYLE.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

SAMPLE_DIR = Path(__file__).parent / "sample_data"
SAMPLE_BRIEFS = {
    "Sample brief: Cold brew launch": "brief_cold_brew_launch.md",
    "Sample brief: Office coffee subscription": "brief_office_subscription.md",
}
TEXT_ASSETS = [a for a in prompts.ASSET_TYPES if a != "Image"]

ss = st.session_state
ss.setdefault("outputs", {})        # asset name -> {"by": provider, "audience": audience}
ss.setdefault("image", None)        # image bytes
ss.setdefault("image_source", "")
ss.setdefault("image_prompt", "")
ss.setdefault("check_result", "")
ss.setdefault("fallback_note", "")


def sample(name: str) -> str:
    return (SAMPLE_DIR / name).read_text(encoding="utf-8")


def save_output(asset: str, text: str, by: str, audience: str) -> None:
    """Keep a generated text so it can be edited, converted and published."""
    ss.outputs[asset] = {"by": by, "audience": audience}
    ss[f"out_{asset}"] = text  # the text box for this asset reads this value


def output_text(asset: str) -> str:
    return ss.get(f"out_{asset}", "")


# ---------------------------------------------------------------- Sidebar: brand kit
with st.sidebar:
    st.title("GECO Content Studio")
    st.caption("On-brand marketing and sales content from a brief.")

    st.header("1. Brand kit")
    guide_files = st.file_uploader("Brand guide and brand voice (PDF, Word, TXT, MD)",
                                   type=["pdf", "docx", "txt", "md"], accept_multiple_files=True)
    sample_files = st.file_uploader("Sample materials (past posts, emails, ads)",
                                    type=["pdf", "docx", "txt", "md"], accept_multiple_files=True)
    # Starts unticked: the app opens empty until a brand kit is uploaded or this box is ticked.
    use_sample_kit = st.checkbox("Use the sample brand kit (fictional SME: Kape Isla)", value=False,
                                 disabled=bool(guide_files))

    if guide_files:
        brand_text = brand.read_uploads(guide_files)
    elif use_sample_kit:
        brand_text = sample("brand_guide.md") + "\n\n" + sample("brand_voice.md")
    else:
        brand_text = ""
    if sample_files:
        samples_text = brand.read_uploads(sample_files)
    elif use_sample_kit:
        samples_text = sample("sample_materials.md")
    else:
        samples_text = ""

    if brand_text:
        st.success(f"Brand kit loaded ({len(brand_text):,} characters"
                   f"{', plus samples' if samples_text else ''}).")
    else:
        st.warning("No brand kit yet. Upload one or tick the sample kit.")
    with st.expander("Preview brand kit"):
        st.text(brand_text[:3000] or "(empty)")

    st.header("2. Settings")
    status = key_status()
    has_text_ai = status["Gemini (text)"] or status["Groq (backup text)"]
    provider = st.selectbox("Text AI", PROVIDERS, index=0 if has_text_ai else len(PROVIDERS) - 1)

    st.header("Service status")
    for name, ok in status.items():
        st.markdown((":green[:material/check_circle:] " if ok else ":gray[:material/radio_button_unchecked:] ") + name)
    st.caption("Images: Pollinations (no key needed).")

system = prompts.system_prompt(brand_text, samples_text)
demo = provider.startswith("Demo")
if demo:
    st.info("Demo mode: outputs are placeholders. Add API keys to `.streamlit/secrets.toml` for real content.")


def run_llm(prompt: str, asset: str, audience: str, action: str = "generated",
            log: bool = True) -> tuple[str, str] | None:
    """Call the text AI, log the result, show a friendly error if it fails."""
    try:
        text, by = generate(system, prompt, provider)
    except LLMError as e:
        st.error(f"Could not write the {asset}. {e}")
        return None
    if llm.last_fallback_reason:
        ss.fallback_note = f"Gemini did not respond ({llm.last_fallback_reason.split(': ', 1)[-1]}), so Groq wrote some of this."
    if log:
        storage.add_entry(action, asset, audience, by, text)
    return text, by


tab_gen, tab_convert, tab_publish, tab_log = st.tabs(
    ["1. Generate", "2. Convert & brand check", "3. Publish", "4. Content log"])

# ---------------------------------------------------------------- Tab 1: Generate
with tab_gen:
    st.subheader("Brief and audience")
    col_brief, col_aud = st.columns([3, 2])

    with col_brief:
        # Kape Isla sample briefs are only offered when the Kape Isla sample kit is ticked.
        brief_options = ["Upload a brief", "Type my own"] + (list(SAMPLE_BRIEFS) if use_sample_kit else [])
        brief_source = st.selectbox("Brief", brief_options)
        default_brief = ""
        if brief_source in SAMPLE_BRIEFS:
            default_brief = sample(SAMPLE_BRIEFS[brief_source])
        elif brief_source == "Upload a brief":
            brief_file = st.file_uploader("Brief file", type=["pdf", "docx", "txt", "md"])
            if brief_file:
                default_brief = brand.read_file(brief_file.name, brief_file.getvalue())
        brief = st.text_area("Brief text (you can edit it)", value=default_brief, height=220,
                             key=f"brief_{brief_source}_{len(default_brief)}")

    with col_aud:
        audience_choice = st.selectbox("Target audience", list(prompts.AUDIENCES) + ["Custom audience"])
        if audience_choice == "Custom audience":
            audience = st.text_input("Audience name", placeholder="e.g. Pharmacy owner").strip() or "General audience"
            audience_note = st.text_area("Describe this audience",
                                         placeholder="e.g. Runs one to three pharmacies; cares about margins, "
                                                     "reliable supply and products customers ask for.")
        else:
            audience = audience_choice
            audience_note = prompts.AUDIENCES[audience_choice]
            st.caption(audience_note)
        recipient = st.text_input("Email recipient's first name", placeholder="e.g. Maria (optional)")
        company = st.text_input("Recipient's company", placeholder="e.g. Bayfront Café Group (optional)")

    assets = st.multiselect("What to generate", prompts.ASSET_TYPES, default=prompts.ASSET_TYPES)

    if st.button("Generate content", icon=":material/auto_awesome:", type="primary", disabled=not (brief.strip() and assets)):
        builders = {
            "LinkedIn post": lambda: prompts.linkedin_post(brief, audience, audience_note),
            "Sales email": lambda: prompts.sales_email(brief, audience, audience_note, recipient, company),
            "Social ad": lambda: prompts.social_ad(brief, audience, audience_note),
            "SEO & A/B ideas": lambda: prompts.seo_ideas(brief, audience, audience_note),
        }
        ss.fallback_note = ""
        progress = st.progress(0.0, text="Starting…")
        for i, asset in enumerate(assets):
            progress.progress(i / len(assets), text=f"Writing {asset}…")
            if asset == "Image":
                result = run_llm(prompts.image_prompt(brief, audience, audience_note), "Image prompt", audience,
                                 log=False)
                # If the text AI is down, build a simple image prompt from the brief's first line.
                first_line = brief.strip().splitlines()[0][:150]
                ss.image_prompt = result[0] if result else f"Marketing photo for: {first_line}, warm natural light"
                ss.image, ss.image_source = generate_image(ss.image_prompt, demo=demo)
                storage.add_entry("generated", "Image", audience, ss.image_source, ss.image_prompt)
            else:
                result = run_llm(builders[asset](), asset, audience)
                if result:
                    save_output(asset, result[0], result[1], audience)
        progress.progress(1.0, text="Done")
        st.toast("Content ready. Edit anything below before publishing.")

    if ss.outputs or ss.image:
        st.divider()
        st.subheader("Results")
        st.caption("Tip for the demo: change the audience and generate again to show tailoring.")
        if ss.fallback_note:
            st.warning(ss.fallback_note, icon=":material/sync:")
        left, right = st.columns([3, 2])
        with left:
            for asset in [a for a in ss.outputs if not a.startswith("Converted")]:
                meta = ss.outputs[asset]
                st.markdown(f"**{asset}** · for *{meta['audience']}* · written by {meta['by']}")
                st.text_area(asset, key=f"out_{asset}", height=200, label_visibility="collapsed")
        with right:
            if ss.image:
                st.markdown(f"**Image** · source: {ss.image_source}")
                st.image(ss.image, width="stretch")
                st.caption(f"Prompt: {ss.image_prompt}")
                st.download_button("Download image", ss.image, file_name="content-image.png", mime="image/png")

# ---------------------------------------------------------------- Tab 2: Convert & brand check
with tab_convert:
    st.subheader("Format conversion")
    available = [a for a in ss.outputs] + ["Paste my own text"]
    # The key changes when new content appears, so the box jumps to the newest content.
    src = st.selectbox("Content to convert", available, key=f"convert_src_{len(available)}")
    if src == "Paste my own text":
        source_text = st.text_area("Your text", height=150, key="convert_paste")
    else:
        source_text = output_text(src)
        st.text_area("Source", source_text, height=150, disabled=True, key=f"convert_preview_{src}")
    target = st.selectbox("Convert into", list(prompts.CONVERT_TARGETS))
    if st.button("Convert", icon=":material/sync_alt:", disabled=not source_text.strip()):
        aud = ss.outputs.get(src, {}).get("audience", "")
        result = run_llm(prompts.convert(source_text, target), f"Converted: {target}", aud, action="converted")
        if result:
            save_output(f"Converted: {target}", result[0], result[1], aud)
    for asset in [a for a in ss.outputs if a.startswith("Converted")]:
        st.markdown(f"**{asset}** · written by {ss.outputs[asset]['by']}")
        st.text_area(asset, key=f"out_{asset}", height=160, label_visibility="collapsed")

    st.divider()
    st.subheader("Brand check")
    st.caption("A second AI pass scores the content against the brand guide before publishing.")
    check_src = st.selectbox("Content to check", list(ss.outputs) or ["(generate something first)"],
                             key="check_src")
    if st.button("Run brand check", icon=":material/verified:", disabled=check_src not in ss.outputs):
        result = run_llm(prompts.brand_check(output_text(check_src)), check_src,
                         ss.outputs[check_src]["audience"], action="brand check")
        if result:
            ss.check_result = result[0]
    if ss.check_result:
        st.text(ss.check_result)

# ---------------------------------------------------------------- Tab 3: Publish
with tab_publish:
    col_tg, col_dc = st.columns(2)

    with col_tg:
        st.subheader(":material/campaign: Telegram channel")
        tg_ready = status["Telegram"]
        if not tg_ready:
            st.warning("Add TELEGRAM_BOT_TOKEN and TELEGRAM_CHANNEL_ID to secrets.toml to enable.")
        tg_choices = [a for a in ss.outputs if a != "Sales email"] or ["(generate something first)"]
        tg_asset = st.selectbox("Post", tg_choices, key="tg_asset")
        tg_text = output_text(tg_asset)
        st.text_area("Preview", tg_text, height=180, disabled=True, key=f"tg_preview_{tg_asset}")
        tg_image = st.checkbox("Attach the image", value=ss.image is not None, disabled=ss.image is None)
        if st.button("Post to Telegram", disabled=not (tg_ready and tg_text)):
            try:
                with st.spinner("Posting…"):
                    msg = post_to_telegram(tg_text, ss.image if tg_image else None)
                storage.add_entry("published", tg_asset, ss.outputs[tg_asset]["audience"],
                                  ss.outputs[tg_asset]["by"], tg_text, platform="Telegram")
                st.success(msg)
            except Exception as e:
                st.error(f"Telegram post failed: {e}")

    with col_dc:
        st.subheader(":material/forum: Discord channel")
        dc_ready = status["Discord"]
        if not dc_ready:
            st.warning("Add DISCORD_WEBHOOK_URL to secrets.toml to enable.")
        dc_choices = list(ss.outputs) or ["(generate something first)"]
        dc_asset = st.selectbox("Post", dc_choices, key="dc_asset")
        dc_text = output_text(dc_asset)
        st.text_area("Preview", dc_text, height=180, disabled=True, key=f"dc_preview_{dc_asset}")
        dc_image = st.checkbox("Attach the image", value=ss.image is not None, disabled=ss.image is None,
                               key="dc_image")
        if st.button("Post to Discord", disabled=not (dc_ready and dc_text)):
            try:
                with st.spinner("Posting…"):
                    msg = post_to_discord(dc_text, ss.image if dc_image else None)
                storage.add_entry("published", dc_asset, ss.outputs[dc_asset]["audience"],
                                  ss.outputs[dc_asset]["by"], dc_text, platform="Discord")
                st.success(msg)
            except Exception as e:
                st.error(f"Discord post failed: {e}")

    st.divider()
    col_mail, _ = st.columns(2)
    with col_mail:
        st.subheader(":material/mail: Email")
        mail_ready = status["Email"]
        if not mail_ready:
            st.warning("Add RESEND_API_KEY (or BREVO_API_KEY, or GMAIL_ADDRESS and GMAIL_APP_PASSWORD) "
                       "to secrets.toml to enable.")
        subject, body = split_subject(output_text("Sales email")) if "Sales email" in ss.outputs else ("", "")
        to = st.text_input("Send to", placeholder="name@example.com")
        subject = st.text_input("Subject", subject, key=f"mail_subject_{hash(subject)}")
        body = st.text_area("Body", body, height=200, key=f"mail_body_{hash(body)}")
        mail_image = st.checkbox("Attach the image ", value=False, disabled=ss.image is None)
        if st.button("Send email", disabled=not (mail_ready and to and body)):
            try:
                with st.spinner("Sending…"):
                    msg = send_email(to, subject, body, ss.image if mail_image else None)
                meta = ss.outputs.get("Sales email", {"audience": "", "by": ""})
                storage.add_entry("published", "Sales email", meta["audience"], meta["by"],
                                  f"Subject: {subject}\n\n{body}", platform=f"Email to {to}")
                st.success(msg)
            except Exception as e:
                st.error(f"Email failed: {e}")

# ---------------------------------------------------------------- Tab 4: Content log
with tab_log:
    st.subheader("Content log")
    log = storage.load_log()
    if log.empty:
        st.info("Nothing logged yet.")
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Assets generated", int((log["action"] == "generated").sum()))
        m2.metric("Published", int((log["action"] == "published").sum()))
        m3.metric("Audiences", log["audience"].nunique())
        m4.metric("Asset types", log["asset_type"].nunique())

        f1, f2, f3 = st.columns(3)
        types = f1.multiselect("Asset type", sorted(log["asset_type"].dropna().unique()))
        auds = f2.multiselect("Audience", sorted(log["audience"].dropna().unique()))
        acts = f3.multiselect("Action", sorted(log["action"].dropna().unique()))
        view = log
        if types:
            view = view[view["asset_type"].isin(types)]
        if auds:
            view = view[view["audience"].isin(auds)]
        if acts:
            view = view[view["action"].isin(acts)]

        st.bar_chart(view.groupby("audience").size().rename("items"), horizontal=True)
        st.dataframe(view.sort_values("timestamp", ascending=False), width="stretch", hide_index=True)

        d1, d2, d3 = st.columns(3)
        d1.download_button("CSV", storage.to_csv(view), "content_log.csv", "text/csv",
                           icon=":material/download:")
        d2.download_button("XLSX", storage.to_xlsx(view), "content_log.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           icon=":material/download:")
        d3.download_button("TSV", storage.to_tsv(view), "content_log.tsv", "text/tab-separated-values",
                           icon=":material/download:")
