import os
import streamlit as st
from scraper import scrape_lp
from analyzer import analyze_step1, analyze_step2, generate_strategy

st.set_page_config(page_title="LP競合分析ツール", layout="wide")

# ── セッション初期化 ────────────────────────────────────────────
for key, default in [
    ("step1_result", None),
    ("step2_results", []),
    ("strategy_result", None),
    ("own_content", None),
    ("competitor_data", {}),
    ("stored_own_url", ""),
    ("stored_goal", ""),
]:
    if key not in st.session_state:
        st.session_state[key] = default

# ── サイドバー ──────────────────────────────────────────────────
with st.sidebar:
    st.header("API設定")
    api_key = st.text_input(
        "Gemini APIキー",
        value=os.environ.get("GEMINI_API_KEY", ""),
        type="password",
        placeholder="AIza...",
    )

    st.header("自社情報")
    own_url = st.text_input("自社サイトURL", placeholder="https://your-service.com")
    goal = st.text_area(
        "達成したい目標",
        placeholder="例: 問い合わせ数を月50件から100件に増やしたい",
        height=120,
    )

# ── タイトル ────────────────────────────────────────────────────
st.title("LP競合分析 → CVR差別化ツール")
st.caption("競合LPを徹底分析し、自社CVRを上げる差別化戦略を立案します")

# ── 競合URL入力 ─────────────────────────────────────────────────
st.subheader("競合LPのURL（最大5社）")
comp_urls = []
for i in range(5):
    url = st.text_input(
        f"競合 {i + 1}",
        placeholder=f"https://competitor{i + 1}.com",
        key=f"comp_{i}",
    )
    if url.strip():
        comp_urls.append(url.strip())

# ── Step 1 ──────────────────────────────────────────────────────
st.divider()
col_title, col_btn = st.columns([4, 1])
with col_title:
    st.header("Step 1｜競合LPマッピング & 優先度づけ")
with col_btn:
    step1_btn = st.button("Step 1 実行", type="primary", use_container_width=True)

if step1_btn:
    errors = []
    if not api_key:
        errors.append("APIキーを入力してください")
    if not own_url:
        errors.append("自社サイトURLを入力してください")
    if not goal:
        errors.append("達成したい目標を入力してください")
    if not comp_urls:
        errors.append("競合URLを1つ以上入力してください")

    if errors:
        for msg in errors:
            st.error(msg)
    else:
        with st.spinner("自社サイトを取得中..."):
            try:
                own_content = scrape_lp(own_url)
                st.session_state.own_content = own_content
                st.session_state.stored_own_url = own_url
                st.session_state.stored_goal = goal
            except Exception as e:
                st.error(f"自社サイトの取得に失敗しました: {e}")
                st.stop()

        competitors = []
        comp_data = {}
        for url in comp_urls:
            with st.spinner(f"競合サイトを取得中: {url}"):
                try:
                    content = scrape_lp(url)
                    competitors.append({"url": url, "content": content})
                    comp_data[url] = content
                except Exception as e:
                    st.warning(f"{url} の取得をスキップしました: {e}")

        if not competitors:
            st.error("競合サイトを1件も取得できませんでした")
            st.stop()

        st.session_state.competitor_data = comp_data

        with st.spinner("AIが競合LPをマッピング・優先度づけ中...（1〜2分）"):
            try:
                result = analyze_step1(
                    st.session_state.own_content,
                    own_url,
                    goal,
                    competitors,
                    api_key,
                )
                st.session_state.step1_result = result
                st.session_state.step2_results = []
                st.session_state.strategy_result = None
                st.success("Step 1 完了！")
            except Exception as e:
                st.error(f"分析に失敗しました: {e}")

if st.session_state.step1_result:
    st.markdown(st.session_state.step1_result)
    st.download_button(
        "Step 1 レポートをダウンロード",
        data=st.session_state.step1_result,
        file_name="step1_mapping.md",
        mime="text/markdown",
    )

# ── Step 2 ──────────────────────────────────────────────────────
st.divider()
col_title, col_btn = st.columns([4, 1])
with col_title:
    st.header("Step 2｜優先LP 詳細分析")
with col_btn:
    step2_disabled = not st.session_state.step1_result
    step2_btn = st.button(
        "Step 2 実行",
        type="primary",
        use_container_width=True,
        disabled=step2_disabled,
    )

if step2_disabled:
    st.info("Step 1 を先に実行してください")
elif step2_btn:
    results = []
    for url, content in st.session_state.competitor_data.items():
        with st.spinner(f"詳細分析中: {url}"):
            try:
                result = analyze_step2(
                    st.session_state.stored_own_url,
                    st.session_state.stored_goal,
                    url,
                    content,
                    api_key,
                )
                results.append({"url": url, "result": result})
            except Exception as e:
                st.warning(f"{url} の詳細分析に失敗しました: {e}")

    st.session_state.step2_results = results
    st.session_state.strategy_result = None
    if results:
        st.success("Step 2 完了！")

if st.session_state.step2_results:
    for item in st.session_state.step2_results:
        with st.expander(f"詳細分析: {item['url']}", expanded=True):
            st.markdown(item["result"])
            safe_name = item["url"].replace("https://", "").replace("http://", "").replace("/", "_")[:50]
            st.download_button(
                "このレポートをダウンロード",
                data=item["result"],
                file_name=f"step2_{safe_name}.md",
                mime="text/markdown",
                key=f"dl2_{item['url']}",
            )

# ── 差別化戦略 ───────────────────────────────────────────────────
st.divider()
col_title, col_btn = st.columns([4, 1])
with col_title:
    st.header("差別化戦略レポート")
with col_btn:
    strategy_disabled = not st.session_state.step2_results
    strategy_btn = st.button(
        "戦略を生成",
        type="primary",
        use_container_width=True,
        disabled=strategy_disabled,
    )

if strategy_disabled and not st.session_state.strategy_result:
    st.info("Step 2 を先に実行してください")
elif strategy_btn:
    step2_texts = [item["result"] for item in st.session_state.step2_results]
    with st.spinner("AIが差別化戦略を策定中...（1〜2分）"):
        try:
            strategy = generate_strategy(
                st.session_state.stored_own_url,
                st.session_state.stored_goal,
                st.session_state.step1_result,
                step2_texts,
                api_key,
            )
            st.session_state.strategy_result = strategy
            st.success("差別化戦略レポートが完成しました！")
        except Exception as e:
            st.error(f"戦略生成に失敗しました: {e}")

if st.session_state.strategy_result:
    st.markdown(st.session_state.strategy_result)
    st.download_button(
        "差別化戦略レポートをダウンロード",
        data=st.session_state.strategy_result,
        file_name="differentiation_strategy.md",
        mime="text/markdown",
    )
