from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


PATTERN = 1

st.set_page_config(
    page_title="先行研究の3D散布図",
    layout="wide"
)

st.markdown("""
<style>
@media (max-width: 768px) {
    .block-container {
        padding-left: 0.5rem;
        padding-right: 0.5rem;
    }
}
</style>
""", unsafe_allow_html=True)

st.title("発達状況")
st.write("遊びを通した発達の様子を確認できます。")

# ========================================
# 基本設定
# ========================================

EXCEL_PATH = Path(__file__).resolve().parent / "デモデータ.xlsx"

TODAY = pd.Timestamp("2026-09-23")
TARGET_ID = 16
MIN_AGE = 42

AGE_POINTS = [33, 36, 39, 41, 42]

STAGE_MAX = {
    "ボール": 5,
    "お絵描き": 4,
    "ぬいぐるみ": 3
}


# ========================================
# 点の色
# ========================================

TODAY_COLOR = "#FF0000"
PAST_COLOR = "#769BC8"
PEER_COLOR = "#A9B0B8"


# ========================================
# 点の大きさ・配置
# ========================================

# 対象児の点の大きさ
POINT_SIZE = 3

# 比較児の点の大きさ
PEER_POINT_SIZE = 4

# 月齢方向に点をずらす最大範囲
JITTER_X = 0.45

# 識別番号・発達段階は固定
JITTER_Y = 0
JITTER_Z = 0

# 対象児の点の不透明度
TARGET_OPACITY = 1.0

# 同月齢児の点の不透明度
SAME_AGE_OPACITY = 0.8


# ========================================
# 初期視点
# ========================================

CAMERA = dict(
    eye=dict(
        x=1.5,
        y=-2.5,
        z=1.0
    ),
    projection=dict(
        type="orthographic"
    )
)

# ========================================
# おもちゃごとの遊び方・動作の説明
# ========================================

PLAY_DESCRIPTIONS = {
    "ボール": {
        1: "両手でボールを下手から投げる",
        2: "両手でボールを頭越しに投げる",
        3: "足の踏み出しや腕の引きはせずに、片手でボールを投げる",
        4: "腕の引きはせずに、ボールを投げる手と同じ側の足を踏み出して片手で投げる",
        5: "腕を後ろに引き、ボールを投げる側と逆の足を踏み出して投げる"
    },

    "お絵描き": {
        1: "線やなぐり書きを描く",
        2: "丸や線などの基本的な図形を描いたり、図形を組み合わせたものを描く",
        3: "複数のさまざまな形を組み合わせて、より複雑なものを描く",
        4: "人や物など、絵画的なものを描く"
    },

    "ぬいぐるみ": {
        1: "ぬいぐるみを振ったり、叩いたりするなど、ぬいぐるみを物として扱う",
        2: "ぬいぐるみに食べ物を食べさせたり、頭をなでたりするなど、ぬいぐるみを相手として扱う",
        3: "ぬいぐるみが座ったり、食べ物を食べたりするなど、ぬいぐるみ自身が行動しているように扱う"
    }
}


# ========================================
# 先行研究に基づく発達の目安
# ========================================

def get_age_reference(toy, age):

    if toy == "ボール":

        if 24 <= age < 48:
            return (
                "2～3歳頃には、段階1の"
                "両手で下手からボールを投げる動作が"
                "見られ始めます。"
            )

        elif 48 <= age < 60:
            return (
                "4歳頃には、段階2の"
                "両手で頭越しにボールを投げる動作が"
                "見られ始めます。"
            )

        elif 60 <= age < 84:
            return (
                "5歳頃には、段階3の片手で投げる動作や、"
                "段階4の投げる手と同じ側の足を"
                "踏み出して投げる動作が見られ始めます。"
                "また、5～6歳頃には、段階5の"
                "腕を後ろに引き、投げる手と反対側の足を"
                "踏み出して投げる動作が見られ始めます。"
            )

    elif toy == "お絵描き":

        if 30 <= age < 33:
            return (
                "30～33か月頃には、段階1の"
                "スクリブル（線やなぐり書き）が"
                "最も多く見られます。"
            )

        elif age == 33:
            return (
                "30～33か月頃には、段階1の"
                "スクリブル（線やなぐり書き）が、"
                "33～36か月頃には、段階2の"
                "ダイアグラム・コンバイン"
                "（丸や線などの基本的な図形やその組み合わせ）が"
                "最も多く見られます。"
            )

        elif 33 < age <= 36:
            return (
                "33～36か月頃には、段階2の"
                "ダイアグラム・コンバイン"
                "（丸や線などの基本的な図形やその組み合わせ）が"
                "最も多く見られます。"
            )

        elif 36 < age < 42:
            return (
                "33～36か月頃には、段階2の"
                "ダイアグラム・コンバイン"
                "（丸や線などの基本的な図形やその組み合わせ）が"
                "42～45か月頃には、段階3の"
                "アグレゲイト"
                "（複数のさまざまな形を組み合わせた描画）が"
                "多く見られます。"
            )

        elif 42 <= age <= 45:
            return (
                "42～45か月頃には、段階3の"
                "アグレゲイト"
                "（複数のさまざまな形を組み合わせた描画）が多く見られます。"
            )

        elif 48 <= age <= 51:
            return (
                "48～51か月頃には、段階4の"
                "人や物などの絵画的なものを描く遊び方が"
                "最も多く見られます。"
            )

    elif toy == "ぬいぐるみ":

        if 7 <= age < 15:
            return (
                "7～9か月頃には、段階1の"
                "ぬいぐるみを振ったり、叩いたりするなど、"
                "ぬいぐるみを物として扱う遊び方が"
                "見られます。"
            )

        elif 15 <= age < 24:
            return (
                "15～21か月頃には、段階2の"
                "ぬいぐるみに食べ物を食べさせたり、"
                "頭をなでたりするなど、"
                "ぬいぐるみを相手として働きかける遊び方が"
                "見られます。"
            )

        elif age >= 24:
            return (
                "24～30か月頃には、段階3の"
                "ぬいぐるみが座ったり、"
                "食べ物を食べたりするなど、"
                "ぬいぐるみ自身が行動しているように"
                "見立てる遊び方が見られます。"
            )

    return "該当する月齢の参考情報はありません。"

# ========================================
# 月齢の計算
# ========================================

def calculate_age(dates, birthdays):

    return (
        (dates.dt.year - birthdays.dt.year) * 12
        + dates.dt.month
        - birthdays.dt.month
        - (dates.dt.day < birthdays.dt.day).astype(int)
    )


# ========================================
# Excelの読み込み
# ========================================

@st.cache_data
def load_data(path, modified_time):

    obs = pd.read_excel(
        path,
        sheet_name="観測データ"
    )

    children = pd.read_excel(
        path,
        sheet_name="子ども基本情報"
    )

    return obs, children


if not EXCEL_PATH.exists():

    st.error(
        "同じフォルダに「デモデータ.xlsx」を置いてください。"
    )

    st.stop()


try:

    df, children = load_data(
        str(EXCEL_PATH),
        EXCEL_PATH.stat().st_mtime
    )

except Exception as exc:

    st.error(
        f"Excelの読み込みに失敗しました：{exc}"
    )

    st.stop()


# ========================================
# 必要な列の確認
# ========================================

required_obs = {
    "識別番号",
    "観測日",
    "おもちゃの種類",
    "発達段階",
    "観測回数"
}

required_children = {
    "識別番号",
    "誕生年月"
}

if (
    not required_obs.issubset(df.columns)
    or not required_children.issubset(children.columns)
):

    st.error(
        "Excelの列名を確認してください。"
    )

    st.stop()


# ========================================
# データの前処理
# ========================================

for frame in (df, children):

    frame["識別番号"] = pd.to_numeric(
        frame["識別番号"],
        errors="coerce"
    )


df["観測日"] = pd.to_datetime(
    df["観測日"],
    errors="coerce"
)

children["誕生年月"] = pd.to_datetime(
    children["誕生年月"],
    errors="coerce"
)

df["発達段階"] = pd.to_numeric(
    df["発達段階"],
    errors="coerce"
)

df["観測回数"] = (
    pd.to_numeric(
        df["観測回数"],
        errors="coerce"
    )
    .fillna(0)
    .clip(lower=0)
    .astype(int)
)

children = (
    children
    .dropna(
        subset=["識別番号", "誕生年月"]
    )
    .drop_duplicates("識別番号")
    .copy()
)

df = df.dropna(
    subset=["識別番号"]
).copy()

for frame in (df, children):

    frame["識別番号"] = (
        frame["識別番号"].astype(int)
    )


# ========================================
# 比較児の抽出
# ========================================

children["現在月齢"] = calculate_age(
    pd.Series(
        TODAY,
        index=children.index
    ),
    children["誕生年月"]
)

# 現在42か月以上の幼児を抽出
# 対象児は除く

eligible_peer_ids = set(
    children.loc[
        (children["識別番号"] != TARGET_ID)
        & (children["現在月齢"] >= MIN_AGE),
        "識別番号"
    ]
)

all_ids = sorted(
    children["識別番号"].unique()
)

df = df.merge(
    children[
        ["識別番号", "誕生年月"]
    ],
    on="識別番号",
    how="left"
)

df = df.dropna(
    subset=[
        "観測日",
        "誕生年月",
        "発達段階"
    ]
).copy()

df["月齢"] = calculate_age(
    df["観測日"],
    df["誕生年月"]
)


# ========================================
# 表示データの抽出
# ========================================

def get_display_data(
    toy,
    display_mode,
    months_before=1
):

    valid = df.loc[
        (df["おもちゃの種類"] == toy)
        & (df["観測日"].dt.normalize() <= TODAY)
        & df["発達段階"].between(
            1,
            STAGE_MAX[toy]
        )
        & (df["観測回数"] > 0)
    ].copy()

    # ====================================
    # 対象児の現在
    # ====================================

    target_today = valid.loc[
        (valid["識別番号"] == TARGET_ID)
        & (
            valid["観測日"].dt.normalize()
            == TODAY
        )
    ].copy()

    parts = [target_today]

    # ====================================
    # 時系列の場合
    # ====================================

    if display_mode == "時系列":

        past_date = (
            TODAY
            - pd.DateOffset(
                months=months_before
            )
        )

        target_past = valid.loc[
            (valid["識別番号"] == TARGET_ID)
            & (
                valid["観測日"].dt.normalize()
                == past_date
            )
        ].copy()

        parts.append(target_past)

    # ====================================
    # 同月齢の場合
    # ====================================

    # パターン①では同月齢を選択した場合のみ
    # 比較児を表示する

    if display_mode == "同月齢":

        peers = valid.loc[
            valid["識別番号"].isin(
                eligible_peer_ids
            )
            & (valid["月齢"] == MIN_AGE)
        ].copy()

        peers["元の行順"] = peers.index

        # 比較児1人につき
        # 42か月時点の最新の記録を1件抽出

        peers = (
            peers.sort_values(
                [
                    "識別番号",
                    "月齢",
                    "観測日",
                    "観測回数",
                    "元の行順"
                ],
                ascending=[
                    True,
                    True,
                    False,
                    False,
                    True
                ]
            )
            .drop_duplicates(
                ["識別番号", "月齢"]
            )
        )

        parts.append(peers)

    # 表示するデータを結合

    result = pd.concat(
        parts,
        ignore_index=True
    )


       # 対象児は観測回数分の点
    # 比較児は1人につき1点
    result["表示点数"] = np.where(
        result["識別番号"] == TARGET_ID,
        result["観測回数"],
        1
    ).astype(int)

    return result


# ========================================
# 点を横一列に並べる処理
# ========================================

def spread_points(source):

    # 観測回数と同じ数だけ点を作成

    expanded = source.loc[
        source.index.repeat(
            source["表示点数"]
        )
    ].reset_index(drop=True)

    # 同じ識別番号・月齢・発達段階の
    # 点をグループ化

    groups = [
        "識別番号",
        "月齢",
        "発達段階"
    ]

    # 集団内での点の番号

    expanded["点番号"] = (
        expanded.groupby(groups)
        .cumcount()
    )

    # 集団内の点の総数

    expanded["点数"] = (
        expanded.groupby(groups)["点番号"]
        .transform("count")
    )

    # 点数に応じて横方向の広がりを調整

    spread_width = np.minimum(
        JITTER_X,
        (expanded["点数"] - 1) * 0.06
    )

    # 中央から左右に均等に点を並べる

    offset = (
        2 * expanded["点番号"]
        / (expanded["点数"] - 1).clip(lower=1)
        - 1
    ) * spread_width

    # 1点の場合は座標をずらさない

    offset = np.where(
        expanded["点数"] > 1,
        offset,
        0
    )

    # 月齢方向に横一列で配置

    expanded["表示月齢"] = (
        expanded["月齢"] + offset
    )

    # 識別番号は固定

    expanded["表示識別番号"] = (
        expanded["識別番号"].astype(float)
    )

    # 発達段階は固定

    expanded["表示発達段階"] = (
        expanded["発達段階"].astype(float)
    )

    return expanded


# ========================================
# 3D散布図の作成
# ========================================

def make_figure(
    source,
    toy,
    display_mode,
    months_before,
    height=420
):

    fig = go.Figure()

    expanded = spread_points(source)

    # ====================================
    # 表示モードに応じた月齢軸の設定
    # ====================================

    if display_mode == "時系列":

        past_age = MIN_AGE - months_before

        # 過去と現在が見える範囲に調整

        x_range = [
            past_age - 0.6,
            MIN_AGE + 0.6
        ]

        # 比較する2つの月齢のみ表示

        x_ticks = [
            past_age,
            MIN_AGE
        ]

    else:

        # 現在・同月齢の場合は
        # 42か月付近にズーム

        x_range = [
            MIN_AGE - 0.6,
            MIN_AGE + 0.6
        ]

        # 42か月のみ目盛りを表示

        x_ticks = [
            MIN_AGE
        ]

    # ====================================
    # 対象児と比較児を分ける
    # ====================================

    peers = expanded.loc[
        expanded["識別番号"] != TARGET_ID
    ]

    target = expanded.loc[
        expanded["識別番号"] == TARGET_ID
    ]

    # ====================================
    # 点を追加する関数
    # ====================================

    def add_points(
        data,
        name,
        color,
        opacity,
        point_size
    ):

        if data.empty:
            return

        fig.add_trace(
            go.Scatter3d(

                x=data["表示月齢"],

                y=data["表示識別番号"],

                z=data["表示発達段階"],

                mode="markers",

                name=name,

                marker=dict(
                    size=point_size,
                    color=color,
                    opacity=opacity,
                    line=dict(
                        width=0
                    )
                ),

                  hoverinfo="skip"
            )
        )

    # ====================================
    # 同月齢児の表示：グレー
    # ====================================

    if display_mode == "同月齢":

        add_points(
            peers,
            "同月齢の子ども",
            PEER_COLOR,
            SAME_AGE_OPACITY,
            PEER_POINT_SIZE
        )

    # ====================================
    # 対象児の過去：青
    # ====================================

    if display_mode == "時系列":

        add_points(
            target.loc[
                target["観測日"].dt.normalize()
                < TODAY
            ],
            f"{months_before}か月前",
            PAST_COLOR,
            TARGET_OPACITY,
            POINT_SIZE
        )

    # ====================================
    # 対象児の現在：赤
    # ====================================

    add_points(
        target.loc[
            target["観測日"].dt.normalize()
            == TODAY
        ],
        "今日"
        if display_mode == "時系列"
        else "お子さん",
        TODAY_COLOR,
        TARGET_OPACITY,
        POINT_SIZE
    )

    # ====================================
    # 軸・目盛り・視点の設定
    # ====================================
   
    fig.update_layout(

        scene=dict(

        domain=dict(
                x=[0.0, 1.0],
                y=[0.08, 0.92]
            ),

            # ----------------------------
            # X軸：月齢
            # ----------------------------

            xaxis=dict(
                title="月齢",
                range=x_range,
                tickmode="array",
                tickvals=x_ticks,
                ticktext=[
                    str(age)
                    for age in x_ticks
                ],
                showgrid=True,
                zeroline=False,
                showspikes=False
            ),

            # ----------------------------
            # Y軸：識別番号
            # ----------------------------

            yaxis=dict(
                title="識別番号",
                range=[
                    0.5,
                    max(all_ids) + 0.5
                ],
                tickmode="array",
                tickvals=[
                    1, 5, 10, 15,
                    16, 20, 25, 30
                ],
                showgrid=True,
                zeroline=False,
                showspikes=False
            ),

            # ----------------------------
            # Z軸：発達段階
            # ----------------------------

            zaxis=dict(
                title="発達段階",
                range=[
                    0.5,
                    STAGE_MAX[toy] + 0.5
                ],
                tickmode="array",
                tickvals=list(
                    range(
                        1,
                        STAGE_MAX[toy] + 1
                    )
                ),
                showgrid=True,
                zeroline=False,
                showspikes=False
            ),

            # ----------------------------
            # 軸の表示比率
            # ----------------------------

            aspectmode="manual",

            aspectratio=dict(
                x=0.9,
                y=1.1,
                z=1.0
            ),

            # 初期視点

            camera=CAMERA,

            # ドラッグによる回転

            dragmode="orbit"
        ),

        height=height,

        margin=dict(
            l=15,
            r=15,
            t=0,
            b=0
        ),

        showlegend=(display_mode != "現在"),

        legend=dict(
            orientation="h",
            y=-0.06,
            x=0
        )
    )

    return fig


# ========================================
# アプリ画面
# ========================================

# おもちゃの選択

toy = st.segmented_control(
    "おもちゃを選択",
    [
        "ボール",
        "お絵描き",
        "ぬいぐるみ"
    ],
    default="ボール"
) or "ボール"


# 表示する情報の選択

display_mode = st.segmented_control(
    "表示する情報",
    [
        "現在",
        "時系列",
        "同月齢"
    ],
    default="現在"
) or "現在"


# ========================================
# 時系列の選択
# ========================================

months_before = 1

if display_mode == "時系列":

    selected = st.selectbox(
        "現在と比較する時期",
        [
            "1か月前",
            "3か月前",
            "6か月前",
            "9か月前"
        ],
        key="history_period"
    )

    months_before = {
        "1か月前": 1,
        "3か月前": 3,
        "6か月前": 6,
        "9か月前": 9
    }[selected]


past_date = (
    TODAY
    - pd.DateOffset(
        months=months_before
    )
)


# ========================================
# 散布図の表示
# ========================================

st.subheader(
    f"{toy}の発達状況"
)

plot_data = get_display_data(
    toy,
    display_mode,
    months_before
)

if plot_data.empty:

    st.info(
        "表示できる観測データがありません。"
    )

else:

    fig = make_figure(
        plot_data,
        toy,
        display_mode,
        months_before
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
        key=f"scatter_{toy}_{display_mode}_{months_before}",
        config={
            "displayModeBar": False,
            "scrollZoom": False
        }
    )


# ========================================
# 表示内容の説明
# ========================================

if display_mode == "現在":

    st.info(
        f"今日（{TODAY:%Y/%m/%d}）の"
        "お子さんの遊びの発達状況を表示しています。"
    )

elif display_mode == "時系列":

    st.info(
        f"{months_before}か月前"
        f"（{past_date:%Y/%m/%d}）と"
        f"今日（{TODAY:%Y/%m/%d}）の"
        "お子さんの遊びの発達状況を表示しています。"
    )

elif display_mode == "同月齢":

    peer_count = plot_data.loc[
        (plot_data["識別番号"] != TARGET_ID)
        & (plot_data["月齢"] == MIN_AGE),
        "識別番号"
    ].nunique()

    st.info(
        "同月齢児の子どもとお子さんの"
        f"今日（{TODAY:%Y/%m/%d}）の遊びの発達状況を表示しています。"
    )

st.caption(
    "ドラッグで3D散布図を回転できます。"
)

st.caption(
    "識別番号は子ども一人ひとりを見分けるための番号です。"
    "同じ番号の点は、同じ子どもの遊びの記録を表しています。"
)

# ========================================
# 月齢に応じた遊びの発達の目安
# ========================================

st.markdown("#### 月齢に応じた遊びの発達の目安")

with st.container(border=True):

    if display_mode == "時系列":

        past_age = MIN_AGE - months_before

        st.markdown(
            f"**{months_before}か月前（{past_age}か月）**"
        )

        st.write(
            get_age_reference(toy, past_age)
        )

        st.markdown(
            f"**現在（{MIN_AGE}か月）**"
        )

        st.write(
            get_age_reference(toy, MIN_AGE)
        )

    else:

        st.markdown(f"**{MIN_AGE}か月**")

        st.write(
            get_age_reference(toy, MIN_AGE)
        )

    st.caption(
        "発達の進み方には個人差があります。"
        "あくまでも発達の目安としてご覧ください。"
    )

# ========================================
# 各発達段階の遊び方・動作の説明
# ========================================

with st.expander("各発達段階の遊び方・動作"):

    descriptions = PLAY_DESCRIPTIONS.get(toy, {})

    for stage, description in descriptions.items():

        st.markdown(f"**段階{stage}**")

        st.write(description)

