import datetime
import random
import time
import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection

# --- ページ基本設定 ---
st.set_page_config(
    page_title="会話中の沈黙に関する調査",
    page_icon="🎬",
    layout="centered",
)

SPREADSHEET_URL = (
    "https://docs.google.com/spreadsheets/d/171d1p0EH9WhiE3iBMK5MzFVz1wqoG7Mx6XPYmbmg16E/edit?usp=sharing"
)
COLUMNS = ["user_id", "gender", "age", "video_name", "rating", "timestamp"]

# --- 1. スプレッドシート接続設定 ---
conn = st.connection("gsheets", type=GSheetsConnection)


def _normalize_df(df: pd.DataFrame | None) -> pd.DataFrame:
    """スプレッドシートのDataFrameを想定列構成に整える"""
    if df is None or df.empty:
        return pd.DataFrame(columns=COLUMNS)
    normalized = df.copy()
    for col in COLUMNS:
        if col not in normalized.columns:
            normalized[col] = pd.Series(dtype="object")
    return normalized[COLUMNS]


def _is_rate_limit_error(err: Exception) -> bool:
    """APIレート制限（429）エラーかどうかを判定する"""
    msg = str(err)
    return "429" in msg or "RATE_LIMIT_EXHAUSTED" in msg or "Quota exceeded" in msg


def _load_sheet_with_retry(max_retries: int = 3) -> pd.DataFrame:
    """リトライ付きでスプレッドシートを読み込む"""
    for attempt in range(max_retries):
        try:
            df = conn.read(spreadsheet=SPREADSHEET_URL, ttl=0)
            return _normalize_df(df)
        except Exception as e:
            if _is_rate_limit_error(e) and attempt < max_retries - 1:
                time.sleep(2 * (attempt + 1))
                continue
            raise


def save_to_gsheets(data_dict: dict) -> bool:
    """1件分の回答をスプレッドシートへ保存する（読み取り削減＋リトライ対応）"""
    with st.status("回答を保存しています...", expanded=False) as status:
        try:
            if "sheet_df" not in st.session_state:
                st.session_state.sheet_df = _load_sheet_with_retry()

            new_row = pd.DataFrame([{col: data_dict.get(col) for col in COLUMNS}])
            candidate_df = pd.concat(
                [st.session_state.sheet_df, new_row], ignore_index=True
            )

            max_retries = 3
            for attempt in range(max_retries):
                try:
                    conn.update(spreadsheet=SPREADSHEET_URL, data=candidate_df)
                    st.session_state.sheet_df = candidate_df
                    status.update(label="✅ 保存しました", state="complete", expanded=False)
                    return True
                except Exception as e:
                    if _is_rate_limit_error(e) and attempt < max_retries - 1:
                        wait_sec = 2 * (attempt + 1)
                        status.update(
                            label=f"⏳ アクセス集中中のため {wait_sec} 秒後に再試行します...",
                            state="running",
                            expanded=False,
                        )
                        time.sleep(wait_sec)
                        continue
                    raise

        except Exception as e:
            # 次回保存時に最新シートを再読み込みできるようキャッシュをリセット
            if "sheet_df" in st.session_state:
                del st.session_state["sheet_df"]
            status.update(label="❌ 保存に失敗しました", state="error", expanded=True)
            st.error(f"エラー詳細: {e}")
            return False


# --- 2. 動画データの設定 ---
VIDEO_DATA = [
    {"name": "C001 002 ①", "url": "https://youtu.be/9fimjgV6YG4"},
    {"name": "K001 004 ①", "url": "https://youtu.be/PapNtGxDVDo"},
    {"name": "K001 004 ②", "url": "https://youtu.be/Gn5dueco4cE"},
    {"name": "K001 004 ③", "url": "https://youtu.be/Be6YvUMwDDI"},
    {"name": "K002 016 ①", "url": "https://youtu.be/gwLIpi58xvw"},
    {"name": "K002 016 ②", "url": "https://youtu.be/eTQZvnNd2TU"},
    {"name": "K002 016 ③", "url": "https://youtu.be/DqpMWpDyMSc"},
    {"name": "K002 016 ④", "url": "https://youtu.be/Op_0PsIWGl4"},
    {"name": "K009 007 ①", "url": "https://youtu.be/lD9fjXvlmxo"},
    {"name": "K009 007 ②", "url": "https://youtu.be/zBrUSmwaIsE"},
    {"name": "K009 007 ③", "url": "https://youtu.be/1Z08N8YPdRg"},
    {"name": "K009 007 ④", "url": "https://youtu.be/fWWj7Ny01H0"},
    {"name": "K009 007 ⑤", "url": "https://youtu.be/UIfmWhfoc7Q"},
    {"name": "K010 006 ①", "url": "https://youtu.be/C4ZNk8g_dK4"},
    {"name": "K010 006 ②", "url": "https://youtu.be/vvLSTZO-LyY"},
    {"name": "K010 006 ③", "url": "https://youtu.be/XbPTk2rU1xI"},
    {"name": "K010 006 ④", "url": "https://youtu.be/SSbEBOtBwGE"},
    {"name": "K010 013b ①", "url": "https://youtu.be/clDJArf80qA"},
    {"name": "K010 013b ②", "url": "https://youtu.be/WIcOun2IKfI"},
    {"name": "K010 013b ③", "url": "https://youtu.be/9KQBfQodfZw"},
    {"name": "K010 013b ④", "url": "https://youtu.be/asQSeLFa7S4"},
    {"name": "K012 002d ①", "url": "https://youtu.be/DDY--Z4zcKo"},
    {"name": "T008 022c ①", "url": "https://youtu.be/QIQmil4nN1Y"},
    {"name": "T008 022c ②", "url": "https://youtu.be/qxSiWdY7fm0"},
    {"name": "T008 022c ③", "url": "https://youtu.be/ft5nbrkVABc"},
    {"name": "T008 022c ④", "url": "https://youtu.be/nTHYWEaSZgo"},
    {"name": "T008 022c ⑤", "url": "https://youtu.be/hVB6CE_iaMY"},
    {"name": "T008 022c ⑥", "url": "https://youtu.be/S0ntR0wR6rQ"},
    {"name": "T010 013 ①", "url": "https://youtu.be/anp6ynx6R1U"},
    {"name": "T010 013 ②", "url": "https://youtu.be/m1t8qsIOMx0"},
    {"name": "T010 013 ③", "url": "https://youtu.be/KGYSjv5nlr0"},
    {"name": "T022 005 ①", "url": "https://youtu.be/Cge5ArV72X4"},
    {"name": "T022 005 ②", "url": "https://youtu.be/ohcojZjLe-c"},
    {"name": "T022 005 ③", "url": "https://youtu.be/jx9C7BuXlAI"},
    {"name": "T022 005 ④", "url": "https://youtu.be/AgMZ_Oaf4gM"},
    {"name": "T022 005 ⑤", "url": "https://youtu.be/YBPrkMqdBb8"},
    {"name": "T022 005 ⑥", "url": "https://youtu.be/2C11M901gMY"},
    {"name": "T022 005 ⑦", "url": "https://youtu.be/wjNAQW4PAYs"},
    {"name": "T022 005 ⑧", "url": "https://youtu.be/LpUb170tyWk"},
    {"name": "T022 012 ①", "url": "https://youtu.be/M1bS-JtvcBs"},
    {"name": "T022 012 ②", "url": "https://youtu.be/G9mZko1XRfQ"},
    {"name": "T022 012 ③", "url": "https://youtu.be/CZv_Rk5f8s8"},
    {"name": "T022 012 ④", "url": "https://youtu.be/sfY7kh8Exag"},
    {"name": "T022 012 ⑤", "url": "https://youtu.be/Tdcl8peCQOE"},
    {"name": "T022 012 ⑥", "url": "https://youtu.be/OJrZ14nwZmg"},
    {"name": "T022 012 ⑦", "url": "https://youtu.be/kAf6B_FNsvQ"},
    {"name": "T023 007 ①", "url": "https://youtu.be/W5EYInBcRao"},
    {"name": "T023 007 ②", "url": "https://youtu.be/r1PK5HC_hE8"},
    {"name": "T023 007 ③", "url": "https://youtu.be/saYNplngVUM"},
]


# --- 3. セッション管理 ---
def init_session() -> None:
    if "initialized" not in st.session_state:
        now = datetime.datetime.now()
        rand_suffix = random.randint(100, 999)
        st.session_state.initialized = True
        st.session_state.page = "consent"
        st.session_state.video_order = random.sample(VIDEO_DATA, len(VIDEO_DATA))
        st.session_state.current_idx = 0
        st.session_state.user_info = {}
        st.session_state.user_id = f"{now.strftime('%Y%m%d_%H%M%S')}_{rand_suffix}"


init_session()


# --- 4. 画面制御 ---
if st.session_state.page == "consent":
    st.title("調査へのご協力のお願い")
    st.info(
        "本調査に協力しないことによる不利益は一切ございません。"
        "収集された回答は研究目的以外には使用しません。\n\n"
        "文学部人文学科行動科学コース認知情報科学専修傳研究室4年 小西健太"
    )
    st.warning("動画の視聴は1回までとしてください。")
    if st.button("同意して次へ", type="primary"):
        st.session_state.page = "demographics"
        st.rerun()

elif st.session_state.page == "demographics":
    st.title("属性情報の入力")
    st.warning("動画の視聴は1回までとしてください。")
    gender = st.radio("性別", ["男", "女", "回答しない", "その他"], index=None)
    age = st.text_input("年齢（半角数字のみ）", placeholder="例: 22")

    if st.button("調査を開始する", type="primary"):
        if gender and age and age.isascii() and age.isdigit():
            st.session_state.user_info = {"gender": gender, "age": int(age)}
            st.session_state.page = "experiment"
            st.rerun()
        else:
            st.error("入力内容を確認してください。性別を選択し、年齢は半角数字のみで入力してください。")

elif st.session_state.page == "experiment":
    total_len = len(st.session_state.video_order)
    idx = st.session_state.current_idx
    current = st.session_state.video_order[idx]

    st.progress(idx / total_len, text=f"進捗: {idx} / {total_len} 完了")
    st.title(f"気まずさの評価 ({idx + 1} / {total_len})")

    st.markdown(
        "**以下の動画を視聴し、最終部分に存在する沈黙について評価してください。"
        "該当の沈黙時には画面左上に赤い点が表示されます。**  \n"
        "評価は動画の最終部分の沈黙のみを対象とし、その他の部分に存在する沈黙については対象外です。"
    )

    st.video(current["url"])
    st.divider()

    score = st.radio(
        "動画の最後にある沈黙の評価を選択してください。（1 = 気まずくない、6 = 気まずい）",
        options=[1, 2, 3, 4, 5, 6],
        horizontal=True,
        index=None,
        key=f"rating_{idx}_{current['url']}",
    )

    if st.button("回答して次へ", type="primary"):
        if score is not None:
            saved = save_to_gsheets(
                {
                    "user_id": st.session_state.user_id,
                    "gender": st.session_state.user_info["gender"],
                    "age": st.session_state.user_info["age"],
                    "video_name": current["name"],
                    "rating": score,
                    "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                }
            )
            if saved:
                if idx + 1 < total_len:
                    st.session_state.current_idx += 1
                    st.rerun()
                else:
                    st.session_state.page = "finish"
                    st.rerun()
        else:
            st.warning("評価（1〜6）を選択してください。")

elif st.session_state.page == "finish":
    st.progress(1.0, text=f"進捗: {len(VIDEO_DATA)} / {len(VIDEO_DATA)} 完了")
    st.title("調査終了")
    st.balloons()
    st.success("回答はすべて正常に保存されました。ご協力ありがとうございました。")
