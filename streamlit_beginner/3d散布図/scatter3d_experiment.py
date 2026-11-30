from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


PATTERN = 2

st.set_page_config(
    page_title="先行研究の3D散布図",
    layout="wide"
)

st.title("遊びの発達状況（3D散布図）")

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

POINT_SIZE = 2

# 月齢方向のずれ
JITTER_X = 0.45

# 識別番号方向のずれ
JITTER_Y = 0.48

# 発達段階方向のずれ
JITTER_Z = 0.20

# 対象児の点の不透明度
TARGET_OPACITY = 0.75

# 比較児の点の不透明度
PEER_OPACITY = 0.25

# 同月齢児を強調するときの不透明度
SAME_AGE_OPACITY = 0.8


# ========================================
# 初期視点
# ========================================

CAMERA = dict(
    eye=dict(
        x=1.7,
        y=-1.7,
        z=0.9
    )
)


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
        & (df["観測日"] <= TODAY)
        & df["発達段階"].between(
            1,
            STAGE_MAX[toy]
        )
        & (df["観測回数"] > 0)
    ].copy()

    # 対象児の現在
    target_today = valid.loc[
        (valid["識別番号"] == TARGET_ID)
        & (
            valid["観測日"].dt.normalize()
            == TODAY
        )
    ].copy()

    parts = [target_today]

    # 時系列の場合は過去の記録を追加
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

    # パターン②
    # どの表示モードでも比較児の各月齢を表示
    ages = AGE_POINTS

    peers = valid.loc[
        valid["識別番号"].isin(
            eligible_peer_ids
        )
        & valid["月齢"].isin(ages)
    ].copy()

    peers["元の行順"] = peers.index

    # 1人・1月齢につき最新の記録を1件抽出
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

    result = pd.concat(
        parts,
        ignore_index=True
    )

    # 対象児は観測回数分の点
    # 比較児は1人・1月齢につき1点
    result["表示点数"] = np.where(
        result["識別番号"] == TARGET_ID,
        result["観測回数"],
        1
    ).astype(int)

    return result


# ========================================
# 点の重なりを軽減する処理
# ========================================

def spread_points(source):

    # 観測回数と同じ数だけ点を作成
    expanded = source.loc[
        source.index.repeat(
            source["表示点数"]
        )
    ].reset_index(drop=True)

    # 同じ座標にある点を分類
    groups = [
        "識別番号",
        "観測日",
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

    # 黄金角を利用して点を分散
    golden_angle = np.pi * (
        3 - np.sqrt(5)
    )

    angle = (
        expanded["点番号"]
        * golden_angle
    )

    # 点の位置を0～1の範囲で計算
    fraction = (
        expanded["点番号"] + 0.5
    ) / expanded["点数"].clip(lower=1)

    # 立体的に点を分散させる
    z_direction = 1 - 2 * fraction

    xy_radius = np.sqrt(
        np.maximum(
            0,
            1 - z_direction ** 2
        )
    )

    # 点数に応じて配置範囲を調整
    spread_scale = np.clip(
        np.cbrt(
            expanded["点数"] / 15
        ),
        0.4,
        1.0
    )

    # 1点の場合は元の座標に表示
    spread_scale = np.where(
        expanded["点数"] > 1,
        spread_scale,
        0
    )

    # 月齢方向に点を分散
    expanded["表示月齢"] = (
        expanded["月齢"]
        + JITTER_X
        * spread_scale
        * xy_radius
        * np.cos(angle)
    )

    # 識別番号方向に点を分散
    expanded["表示識別番号"] = (
        expanded["識別番号"]
        + JITTER_Y
        * spread_scale
        * xy_radius
        * np.sin(angle)
    )

    # 発達段階方向にも少しだけ分散
    expanded["表示発達段階"] = (
        expanded["発達段階"].astype(float)
        + JITTER_Z
        * spread_scale
        * z_direction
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
    height=700
):

    fig = go.Figure()

    expanded = spread_points(source)

    peers = expanded.loc[
        expanded["識別番号"] != TARGET_ID
    ]

    target = expanded.loc[
        expanded["識別番号"] == TARGET_ID
    ]

    def add_points(
        data,
        name,
        color,
        opacity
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
                    size=POINT_SIZE,
                    color=color,
                    opacity=opacity,
                    line=dict(
                        width=0
                    )
                ),

                # 表示用の座標ではなく
                # 元のデータを詳細情報に使用
                customdata=np.column_stack([
                    data["識別番号"],
                    data["月齢"],
                    data["発達段階"]
                ]),

                hovertemplate=(
                    "識別番号：%{customdata[0]:.0f}<br>"
                    "月齢：%{customdata[1]:.0f}<br>"
                    "段階：%{customdata[2]:.0f}"
                    "<extra></extra>"
                )
            )
        )

    # ====================================
    # 比較児の表示
    # ====================================

    if display_mode == "同月齢":

        # 42か月以外の比較児は薄いグレー
        add_points(
            peers.loc[
                peers["月齢"] != MIN_AGE
            ],
            "背景の比較児",
            PEER_COLOR,
            PEER_OPACITY
        )

        # 42か月時点の比較児を強調
        add_points(
            peers.loc[
                peers["月齢"] == MIN_AGE
            ],
            "同月齢の比較児",
            PEER_COLOR,
            SAME_AGE_OPACITY
        )

    else:

        # 現在・時系列では全比較児を薄く表示
        add_points(
            peers,
            "背景の比較児",
            PEER_COLOR,
            PEER_OPACITY
        )

    # ====================================
    # 対象児の過去：青
    # ====================================

    add_points(
        target.loc[
            target["観測日"].dt.normalize()
            < TODAY
        ],
        f"{months_before}か月前",
        PAST_COLOR,
        TARGET_OPACITY
    )

    # ====================================
    # 対象児の現在：赤
    # ====================================

    add_points(
        target.loc[
            target["観測日"].dt.normalize()
            == TODAY
        ],
        "現在"
        if display_mode == "時系列"
        else "対象児",
        TODAY_COLOR,
        TARGET_OPACITY
    )

    # ====================================
    # 軸・目盛り・視点の設定
    # ====================================

    fig.update_layout(

        scene=dict(

            # X軸：月齢
            xaxis=dict(
                title="月齢",
                range=[32, 43],
                tickmode="array",
                tickvals=AGE_POINTS
            ),

            # Y軸：識別番号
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
                ]
            ),

            # Z軸：発達段階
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
                )
            ),

            # 軸の表示比率を調整
            aspectmode="manual",

            aspectratio=dict(
                x=1.2,
                y=1.5,
                z=1.0
            ),

            camera=CAMERA
        ),

        height=height,

        margin=dict(
            l=0,
            r=0,
            t=0,
            b=0
        ),

        showlegend=True,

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

st.caption(
    "パターン②：比較児の各月齢を常に表示"
)

toy = st.segmented_control(
    "おもちゃを選択",
    [
        "ボール",
        "お絵描き",
        "ぬいぐるみ"
    ],
    default="ボール"
) or "ボール"

display_mode = st.segmented_control(
    "表示する情報",
    [
        "現在",
        "時系列",
        "同月齢"
    ],
    default="現在"
) or "現在"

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
        "対象児の遊びの発達状況を表示しています。"
    )

elif display_mode == "時系列":

    st.info(
        f"今日（{TODAY:%Y/%m/%d}）と"
        f"{months_before}か月前"
        f"（{past_date:%Y/%m/%d}）の"
        "対象児の遊びの発達状況を表示しています。"
    )

elif display_mode == "同月齢":

    peer_count = plot_data.loc[
        (plot_data["識別番号"] != TARGET_ID)
        & (plot_data["月齢"] == MIN_AGE),
        "識別番号"
    ].nunique()

    st.info(
        f"対象児と比較児{peer_count}人の"
        f"{MIN_AGE}か月時点の記録を確認できます。"
        "発達の進み方には個人差があります。"
    )

st.caption(
    "グレー：比較児の"
    "33・36・39・41・42か月時点の記録"
)

if display_mode == "同月齢":

    st.caption(
        "濃いグレー：42か月時点／"
        "薄いグレー：その他の月齢"
    )

st.caption(
    "ドラッグで3D散布図を回転できます。"
)

st.caption(
    "点の重なりを軽減するため、"
    "表示位置をわずかにずらしています。"
)
