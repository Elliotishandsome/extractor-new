"""Streamlit interface for the Wikipedia Article Extractor."""

import streamlit as st

from wikipedia_extractor_core import (
    WikipediaExtractor,
    format_txt,
    numbered_filename,
    safe_filename,
)


st.set_page_config(page_title="Wikipedia Extractor", layout="wide")


def _clear_preview():
    """Discard extracted text when the section selection changes."""
    st.session_state.sections = []


def _record_download(filename):
    """Remember a download-button click in this session."""
    if filename not in st.session_state.downloaded_filenames:
        st.session_state.downloaded_filenames.append(filename)


with st.sidebar:
    st.header("Controls")

    if st.button("Start Over"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

defaults = {
    "topic": None,
    "article": None,
    "titles": [],
    "selected": [],
    "sections": [],
    "saved_path": None,
    "pending_overwrite": None,
    "pending_filename": None,
    "downloaded_filenames": [],
}

for key, default in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = default

st.title("Wikipedia Article Extractor")

with st.expander("How to use this app", expanded=True):
    st.markdown(
        "1. Enter a topic in the search box below.\n"
        "2. Select the section(s) you want to extract.\n"
        "3. Click **Extract** to preview the content.\n"
        "4. Click **Download .txt** to save it to your computer."
    )

progress_columns = st.columns(4)

with st.form("search_form"):
    st.text_input("Enter a topic", value=None, key="topic")
    search_submitted = st.form_submit_button("Search")

if search_submitted:
    st.session_state.article = None
    st.session_state.titles = []
    st.session_state.selected = []
    st.session_state.sections = []
    st.session_state.saved_path = None
    st.session_state.pending_overwrite = None
    st.session_state.pending_filename = None

    with st.spinner("Searching Wikipedia..."):
        st.session_state.article = WikipediaExtractor(
            st.session_state.topic or ""
        )

    article = st.session_state.article
    if article.error is None:
        st.session_state.titles = [
            heading.get_text(strip=True)
            for heading in article.get_headings()
        ]

article = st.session_state.article

if article is not None:
    if article.error is not None:
        st.error(article.error)

    else:
        st.success(f"Article found: {article.title}")
        st.markdown(f"[{article.url}]({article.url})")
        st.caption(
            "Each option is a top-level section. Selecting a section also "
            "includes its subsections (e.g. 'Geography' includes 'Climate', "
            "'Environment', 'Architecture')."
        )

        titles = st.session_state.titles
        st.multiselect(
            "Sections to extract",
            options=list(range(len(titles))),
            format_func=lambda index: titles[index],
            key="selected",
            on_change=_clear_preview,
        )

        if st.button("Extract", disabled=not st.session_state.selected):
            headings = article.get_headings()
            selected_headings = [
                headings[index]
                for index in st.session_state.selected
            ]

            try:
                extracted_text = article.extract_sections(selected_headings)
                st.session_state.sections = extracted_text.split("\n")
            except Exception as error:
                st.session_state.sections = []
                st.error(f"Could not extract the selected sections: {error}")

        if st.session_state.sections:
            with st.container(border=True):
                st.subheader("Preview")
                st.code("\n".join(st.session_state.sections), language=None)

            proposed_filename = safe_filename(article.title) + ".txt"
            downloaded_filenames = st.session_state.downloaded_filenames

            if proposed_filename in downloaded_filenames:
                st.warning(
                    "You already downloaded a file with this name in this "
                    "session. Downloading again will add (2) to the name."
                )

            filename = proposed_filename
            counter = 1
            while filename in downloaded_filenames:
                filename = numbered_filename(article.title, counter)
                counter += 1

            st.download_button(
                label="Download .txt",
                data=format_txt(
                    article.title,
                    article.url,
                    st.session_state.sections,
                ),
                file_name=filename,
                mime="text/plain",
                key="download_btn",
                on_click=_record_download,
                args=(filename,),
            )

for column, (label, key) in zip(
    progress_columns,
    [
        ("Search", "topic"),
        ("Select", "titles"),
        ("Extract", "sections"),
        ("Download", "downloaded_filenames"),
    ],
):
    checkmark = "✅ " if st.session_state[key] else "⬜ "
    column.caption(f"{checkmark}{label}")

st.caption("Content from Wikipedia, CC BY-SA 4.0.")
st.write(st.session_state)
