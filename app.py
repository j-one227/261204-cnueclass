import io
import random
import wave
from html import escape

import numpy as np
import plotly.graph_objects as go
import streamlit as st


TERRAINS = {
    "꾸준히 올라가는 지형": [10, 20, 30, 40, 50, 60, 70, 80],
    "솟았다가 내려가는 지형": [20, 40, 60, 90, 70, 50, 30, 10],
    "평평하다가 갑자기 솟는 지형": [20, 20, 20, 20, 70, 70, 70, 70],
    "들쭉날쭉한 지형": [30, 70, 20, 80, 30, 90, 40, 60],
}

QUIZ_GRAPHS = {
    "A": TERRAINS["꾸준히 올라가는 지형"],
    "B": TERRAINS["솟았다가 내려가는 지형"],
    "C": TERRAINS["평평하다가 갑자기 솟는 지형"],
    "D": TERRAINS["들쭉날쭉한 지형"],
}

SONAR_TERRAIN = [10, 20, 40, 30, 50, 70, 60, 90]
REEF_TERRAIN = [20, 30, 40, 90, 50, 40, 30, 20]
ROUTE_TERRAINS = {
    "항로 A": [10, 30, 50, 80, 70, 40, 30, 10],
    "항로 B": [10, 20, 30, 40, 50, 60, 70, 80],
}

SAMPLE_RATE = 22050
NOTE_SECONDS = 0.4
POINTS = list(range(1, 9))
FONT_FAMILY = "'Noto Sans KR', 'Malgun Gothic', sans-serif"
PREVIOUS_STAGES = {1: 0, 2: 1, 3: 2, 4: 3, 5: 4, 6: 5}


def make_sonar_audio(heights):
    """높이 자료를 0.4초씩 이어지는 음으로 바꾸어 WAV 바이트를 만든다."""
    note_samples = int(SAMPLE_RATE * NOTE_SECONDS)
    fade_samples = int(SAMPLE_RATE * 0.01)
    audio_parts = []

    for height in heights:
        frequency = 220 + (height / 100) * (880 - 220)
        times = np.arange(note_samples) / SAMPLE_RATE
        envelope = np.ones(note_samples)
        envelope[:fade_samples] = np.linspace(0, 1, fade_samples)
        envelope[-fade_samples:] = np.linspace(1, 0, fade_samples)
        note = 0.35 * np.sin(2 * np.pi * frequency * times) * envelope
        audio_parts.append(note)

    samples = np.concatenate(audio_parts)
    pcm_samples = np.asarray(samples * 32767, dtype=np.int16)
    audio_buffer = io.BytesIO()

    with wave.open(audio_buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(SAMPLE_RATE)
        wav_file.writeframes(pcm_samples.tobytes())

    return audio_buffer.getvalue()


def make_graph(heights, title, highlight_segment=None, comparison=None):
    """Plotly로 지점별 높이를 꺾은선그래프로 그린다."""
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=POINTS,
            y=heights,
            mode="lines+markers",
            name=title,
            line={"color": "#67d9ff", "width": 3},
            marker={"size": 9},
        )
    )

    if comparison is not None:
        figure.add_trace(
            go.Scatter(
                x=POINTS,
                y=comparison,
                mode="lines+markers",
                name="실제 지형",
                line={"color": "#f28e2b", "width": 3, "dash": "dash"},
                marker={"size": 8},
            )
        )

    if highlight_segment is not None:
        first_point = highlight_segment
        figure.add_trace(
            go.Scatter(
                x=[first_point, first_point + 1],
                y=[heights[first_point - 1], heights[first_point]],
                mode="lines+markers",
                name="가장 크게 변한 구간",
                line={"color": "red", "width": 6},
                marker={"color": "red", "size": 11},
            )
        )

    figure.update_layout(
        title=title,
        xaxis_title="지점",
        yaxis_title="지형 높이(m)",
        font={"family": FONT_FAMILY, "size": 14, "color": "#e6f4ff"},
        title_font={"family": FONT_FAMILY, "size": 18, "color": "#e6f4ff"},
        paper_bgcolor="rgba(0, 0, 0, 0)",
        plot_bgcolor="rgba(5, 23, 45, 0.72)",
        legend={
            "orientation": "h",
            "y": -0.25,
            "font": {"family": FONT_FAMILY, "size": 13, "color": "#e6f4ff"},
        },
        margin={"l": 25, "r": 20, "t": 55, "b": 65},
        height=460,
    )
    figure.update_xaxes(
        tickmode="array",
        tickvals=POINTS,
        title_font={"family": FONT_FAMILY, "size": 15, "color": "#e6f4ff"},
        tickfont={"family": FONT_FAMILY, "size": 13, "color": "#e6f4ff"},
        color="#e6f4ff",
        linecolor="rgba(190, 225, 245, 0.65)",
        gridcolor="rgba(150, 195, 220, 0.18)",
        zerolinecolor="rgba(150, 195, 220, 0.3)",
    )
    figure.update_yaxes(
        range=[0, 100],
        dtick=10,
        ticksuffix=" m",
        title_font={"family": FONT_FAMILY, "size": 15, "color": "#e6f4ff"},
        tickfont={"family": FONT_FAMILY, "size": 13, "color": "#e6f4ff"},
        color="#e6f4ff",
        linecolor="rgba(190, 225, 245, 0.65)",
        gridcolor="rgba(150, 195, 220, 0.18)",
        zerolinecolor="rgba(150, 195, 220, 0.3)",
    )
    return figure


def make_completed_map(heights):
    figure = go.Figure(
        go.Scatter(
            x=list(range(1, len(heights) + 1)),
            y=heights,
            mode="lines+markers",
            name="해저 지형",
            line={"color": "#67d9ff", "width": 4},
            marker={"color": "#b8efff", "size": 8},
            fill="tozeroy",
            fillcolor="rgba(5, 42, 82, 0.92)",
            hovertemplate="탐사 지점 %{x}<br>높이 %{y}m<extra></extra>",
        )
    )
    for boundary in (8.5, 16.5, 24.5):
        figure.add_vline(
            x=boundary,
            line={"color": "rgba(180, 225, 250, 0.45)", "dash": "dash"},
        )

    figure.update_layout(
        title="완성된 바닷속 지도",
        xaxis_title="탐사 순서 (작전 1 → 작전 4)",
        yaxis_title="지형 높이(m)",
        font={"family": FONT_FAMILY, "size": 14, "color": "#e6f4ff"},
        title_font={"family": FONT_FAMILY, "size": 24, "color": "#e6f4ff"},
        paper_bgcolor="rgba(0, 0, 0, 0)",
        plot_bgcolor="rgba(5, 23, 45, 0.72)",
        showlegend=False,
        margin={"l": 35, "r": 30, "t": 70, "b": 75},
        height=650,
        annotations=[
            {
                "x": x,
                "y": y,
                "text": text,
                "showarrow": False,
                "font": {"family": FONT_FAMILY, "size": 27, "color": "#ffffff"},
                "bgcolor": "rgba(5, 23, 45, 0.72)",
                "borderpad": 5,
            }
            for x, y, text in (
                (3, 108, "🐙"),
                (11, 72, "🐠"),
                (19, 110, "🦈"),
                (27, 35, "⚓ 난파선"),
            )
        ],
    )
    figure.update_xaxes(
        range=[0.5, len(heights) + 0.5],
        tickmode="array",
        tickvals=list(range(1, len(heights) + 1)),
        tickfont={"family": FONT_FAMILY, "size": 11, "color": "#e6f4ff"},
        title_font={"family": FONT_FAMILY, "size": 16, "color": "#e6f4ff"},
        color="#e6f4ff",
        gridcolor="rgba(150, 195, 220, 0.16)",
    )
    figure.update_yaxes(
        range=[0, 125],
        dtick=10,
        ticksuffix=" m",
        tickfont={"family": FONT_FAMILY, "size": 13, "color": "#e6f4ff"},
        title_font={"family": FONT_FAMILY, "size": 16, "color": "#e6f4ff"},
        color="#e6f4ff",
        gridcolor="rgba(150, 195, 220, 0.18)",
    )
    return figure


def show_graph(heights, title, key, highlight_segment=None, comparison=None):
    figure = make_graph(
        heights,
        title,
        highlight_segment=highlight_segment,
        comparison=comparison,
    )
    st.plotly_chart(figure, width="stretch", key=key)


@st.fragment
def render_sonar_graph_editor():
    input_columns = st.columns(4)
    student_heights = []
    for index, point in enumerate(POINTS):
        with input_columns[index % 4]:
            height = st.number_input(
                f"{point}번 지점 높이 (m)",
                min_value=0,
                max_value=100,
                step=10,
                key=f"student_height_{point}",
                disabled=st.session_state.get("mission2_complete", False),
            )
        student_heights.append(height)

    st.session_state.student_graph_heights = student_heights
    show_graph(student_heights, "네 그래프", "student_graph")


@st.fragment
def render_quiz_graph_choice():
    st.radio(
        "소리와 같은 모양의 그래프를 골라라",
        list(QUIZ_GRAPHS),
        format_func=lambda letter: f"그래프 {letter}",
        horizontal=True,
        key="quiz_answer",
        on_change=lambda: st.session_state.update(
            quiz_answer_draft=st.session_state.quiz_answer
        ),
    )


def play_sonar_button(label, heights, key):
    if st.button(label, key=key):
        st.audio(make_sonar_audio(heights), format="audio/wav")


def show_notice(message, kind="info"):
    colors = {
        "info": ("#d9f1fb", "#082238", "#67d9ff"),
        "success": ("#dff6e8", "#123a25", "#64c987"),
        "warning": ("#fff0cc", "#49320a", "#e7b84b"),
    }
    background, foreground, border = colors[kind]
    st.markdown(
        f'<div role="status" style="background:{background};color:{foreground};'
        f'border-left:5px solid {border};border-radius:8px;padding:12px 16px;'
        f'margin:8px 0;font-weight:600">{escape(message)}</div>',
        unsafe_allow_html=True,
    )


def lose_oxygen(widget_keys, progress_keys):
    st.session_state.oxygen = max(0, st.session_state.oxygen - 1)
    if st.session_state.oxygen == 0:
        st.session_state.pending_oxygen_reset = {
            "message": "산소 부족! 수면으로 올라가 산소를 채우고 다시 잠수하자!",
            "widget_keys": widget_keys,
            "progress_keys": progress_keys,
        }
        st.rerun()


def finish_mission(number):
    completed = st.session_state.completed_missions
    if number not in completed:
        completed.append(number)


def promote_after_mission(number):
    promotions = {
        1: ("음파 탐지병", "🔊"),
        2: ("탐지 반장", "📡"),
        3: ("부함장", "⚓"),
        4: ("함장", "👑"),
    }
    if number <= st.session_state.rank_level:
        return None

    rank, badge = promotions[number]
    st.session_state.rank_level = number
    st.session_state.rank = rank
    st.session_state.rank_badge = badge
    return f"축하한다! {badge} {rank}으로 승진했다!"


def restart_operation():
    st.session_state.clear()


def go_to_previous_stage():
    previous_stage = PREVIOUS_STAGES.get(st.session_state.stage)
    if previous_stage is not None:
        st.session_state.stage = previous_stage


st.set_page_config(
    page_title="딥 소나 작전",
    page_icon="🌊",
    layout="wide",
)

st.markdown(
    """
    <style>
    :root {
        color-scheme: dark;
        --navy-deep: #061426;
        --navy-panel: #0b2038;
        --navy-card: #102b46;
        --sky-bright: #67d9ff;
        --text-main: #e6f4ff;
        --text-muted: #a9c5d9;
    }

    .stApp {
        background:
            radial-gradient(ellipse at 50% -18%, #17486a 0%, transparent 52%),
            linear-gradient(155deg, #081a30 0%, var(--navy-deep) 68%, #09213a 100%);
        color: var(--text-main);
    }

    [data-testid="stHeader"] {
        background: rgba(6, 20, 38, 0.82);
    }

    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0d2945 0%, #07182c 100%);
        border-right: 1px solid rgba(103, 217, 255, 0.2);
    }

    [data-testid="stSidebar"] > div:first-child {
        background: transparent;
    }

    .stApp h1, .stApp h2, .stApp h3 {
        color: #dff6ff;
        letter-spacing: 0.01em;
    }

    .stApp p, .stApp label, [data-testid="stMarkdownContainer"] {
        color: var(--text-main);
    }

    [data-testid="stVerticalBlockBorderWrapper"],
    [data-testid="stTable"],
    [data-testid="stDataFrame"] {
        border-color: rgba(103, 217, 255, 0.2);
    }

    .stButton > button {
        color: #eafaff;
        background: linear-gradient(135deg, #123b5b, #0d2b47);
        border: 1px solid rgba(103, 217, 255, 0.52);
        border-radius: 0.65rem;
        transition: border-color 150ms ease, background 150ms ease;
    }

    .stButton > button:hover {
        color: #ffffff;
        background: #17496a;
        border-color: var(--sky-bright);
    }

    .stButton > button[kind="primary"] {
        color: #041522;
        background: linear-gradient(135deg, #86e5ff, #45bce9);
        border: 0;
        font-weight: 700;
    }

    [data-baseweb="input"] > div,
    [data-baseweb="textarea"] > div,
    [data-baseweb="select"] > div {
        background-color: #0a1d32 !important;
        border-color: rgba(103, 217, 255, 0.35) !important;
    }

    [data-baseweb="input"] input,
    [data-baseweb="textarea"] textarea,
    [data-baseweb="select"] [role="combobox"] {
        color: #e6f4ff !important;
        -webkit-text-fill-color: #e6f4ff !important;
        caret-color: #67d9ff;
    }

    .stButton > button[kind="primary"],
    .stButton > button[kind="primary"] * {
        color: #041522 !important;
    }

    [data-testid="stAlert"] {
        color: #e6f4ff !important;
        background-color: #102b46 !important;
        border: 1px solid rgba(103, 217, 255, 0.35);
        opacity: 1 !important;
    }

    [data-testid="stAlert"] *,
    [data-testid="stToast"] *,
    [data-testid="stWidgetLabel"] *,
    [data-testid="stCaptionContainer"] * {
        color: #e6f4ff !important;
        opacity: 1 !important;
    }

    [data-testid="stAudio"] {
        filter: saturate(0.85);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.session_state.setdefault("stage", 0)
st.session_state.setdefault("crew_name", "")
st.session_state.setdefault("completed_missions", [])
st.session_state.setdefault("collected_terrains", {})
st.session_state.setdefault("quiz_graph", random.choice(list(QUIZ_GRAPHS)))
st.session_state.setdefault("custom_graph_snapshot", None)
st.session_state.setdefault("oxygen", 5)
st.session_state.setdefault("rank_level", 0)
st.session_state.setdefault("rank", "훈련병")
st.session_state.setdefault("rank_badge", "🪖")

oxygen_reset_notice = None
pending_oxygen_reset = st.session_state.pop("pending_oxygen_reset", None)
if pending_oxygen_reset is not None:
    for key in pending_oxygen_reset["widget_keys"]:
        st.session_state.pop(key, None)
    for key in pending_oxygen_reset["progress_keys"]:
        st.session_state.pop(key, None)
    st.session_state.collected_terrains.pop(st.session_state.stage, None)
    st.session_state.oxygen = 5
    oxygen_reset_notice = pending_oxygen_reset["message"]

stage_names = {
    0: "🚢 승선 준비",
    1: "🌊 작전 1: 음파 소리 훈련",
    2: "🔊 작전 2: 해저 지형 탐지",
    3: "🛟 작전 3: 암초 찾기",
    4: "🧭 작전 4: 항로 결정",
    5: "🎉 작전 완료",
    6: "🎧 나만의 해저 지형 만들기",
}

with st.sidebar:
    st.header("잠수함 상황판")
    st.write(f"승무원: **{st.session_state.crew_name or '아직 이름을 안 적었네'}**")
    st.write(f"현재 단계: **{stage_names[st.session_state.stage]}**")
    st.write(f"성공한 작전 수: **{len(st.session_state.completed_missions)} / 4**")
    oxygen_gauge = st.empty()
    st.write(f"계급: **{st.session_state.rank_badge} {st.session_state.rank}**")
    if st.session_state.stage in PREVIOUS_STAGES:
        st.button(
            "◀ 이전 단계로",
            key="previous_stage",
            on_click=go_to_previous_stage,
        )
    st.button("처음부터 다시 하기", on_click=restart_operation)

st.title("🌊 딥 소나 작전: 소리로 그리는 바닷속 지도")
if oxygen_reset_notice:
    show_notice(
        f"{oxygen_reset_notice} 작전을 처음부터 다시 시작한다.",
        "warning",
    )

if st.session_state.stage == 0:
    st.header("🚢 승선 화면")
    st.text_input(
        "승무원 이름을 적어라",
        value=st.session_state.crew_name,
        key="crew_name_input",
    )
    show_notice("함장의 작전 브리핑: 미지의 해역을 통과할 안전한 항로를 찾아라!")
    st.subheader("작전 순서")
    st.markdown(
        """
        1. **음파 소리 훈련**: 소리를 듣고 그래프 모양을 찾아라.
        2. **해저 지형 탐지**: 높이를 읽고 꺾은선그래프를 그려라.
        3. **암초 찾기**: 가장 가파른 곳과 숨은 높이를 찾아라.
        4. **항로 결정**: 더 안전한 길을 골라 함장에게 보고하라.
        """
    )
    if st.button("작전 시작", type="primary"):
        if st.session_state.crew_name_input.strip():
            st.session_state.crew_name = st.session_state.crew_name_input.strip()
            st.session_state.stage = 1
            st.rerun()
        else:
            show_notice("승무원 이름부터 적어라!", "warning")

elif st.session_state.stage == 1:
    st.header("🔊 작전 1: 음파 소리 훈련")
    st.write("잠망경은 닫아 두고 소리만 들어라. 어떤 그래프의 모양일까?")
    quiz_letter = st.session_state.quiz_graph
    quiz_heights = QUIZ_GRAPHS[quiz_letter]

    graph_columns = st.columns(4)
    for column, (letter, heights) in zip(graph_columns, QUIZ_GRAPHS.items()):
        with column:
            show_graph(heights, f"그래프 {letter}", f"quiz_graph_{letter}")

    play_sonar_button("작전 소리 듣기", quiz_heights, "quiz_sonar_audio")
    if "quiz_answer" not in st.session_state and "quiz_answer_draft" in st.session_state:
        st.session_state.quiz_answer = st.session_state.quiz_answer_draft
    render_quiz_graph_choice()
    answer = st.session_state.quiz_answer

    if st.button("정답 확인", key="quiz_check"):
        if answer == quiz_letter:
            show_notice("정답이다! 소리의 높낮이를 잘 들었구나.", "success")
            finish_mission(1)
            st.session_state.collected_terrains[1] = list(quiz_heights)
            st.session_state.mission1_complete = True
            promotion = promote_after_mission(1)
            if promotion:
                show_notice(promotion, "success")
        else:
            lose_oxygen(
                ["quiz_answer"],
                ["mission1_complete", "quiz_answer_draft"],
            )
            show_notice(
                "소리가 어디서 높아지고 어디서 낮아지는지 다시 들어 볼까?",
                "warning",
            )

    if st.session_state.get("mission1_complete"):
        st.button(
            "다음 작전으로",
            key="to_mission2",
            type="primary",
            on_click=lambda: st.session_state.update(stage=2),
        )

elif st.session_state.stage == 2:
    st.header("🌊 작전 2: 해저 지형 탐지")
    st.write("탐지 자료를 보고 지점마다 높이를 그래프로 옮겨라.")
    st.table(
        {
            "지점": [f"{point}번" for point in POINTS],
            "높이 (m)": [f"{height} m" for height in SONAR_TERRAIN],
        }
    )

    st.subheader("네가 그린 꺾은선그래프")
    saved_student_heights = st.session_state.get("student_graph_heights", [0] * 8)
    for point, saved_height in zip(POINTS, saved_student_heights):
        widget_key = f"student_height_{point}"
        if widget_key not in st.session_state:
            st.session_state[widget_key] = saved_height
    render_sonar_graph_editor()
    student_heights = st.session_state.student_graph_heights

    audio_columns = st.columns(2)
    with audio_columns[0]:
        play_sonar_button(
            "내 그래프 소리로 듣기", student_heights, "student_graph_audio"
        )
    with audio_columns[1]:
        play_sonar_button(
            "실제 음파 소리 듣기", SONAR_TERRAIN, "actual_sonar_audio"
        )

    if st.button("확인하기", type="primary", key="sonar_check"):
        wrong_points = [
            str(point)
            for point, student_height, actual_height in zip(
                POINTS, student_heights, SONAR_TERRAIN
            )
            if student_height != actual_height
        ]
        if wrong_points:
            points_text = ", ".join(f"{point}번" for point in wrong_points)
            st.session_state.mission2_complete = False
            lose_oxygen(
                [f"student_height_{point}" for point in POINTS],
                ["mission2_complete", "student_graph_heights"],
            )
            show_notice(f"{points_text} 지점의 눈금을 다시 읽어 볼까?", "warning")
        else:
            st.session_state.mission2_complete = True
            finish_mission(2)
            st.session_state.collected_terrains[2] = list(SONAR_TERRAIN)
            show_notice("모두 맞았다! 네 그래프와 실제 지형이 딱 맞는구나.", "success")
            promotion = promote_after_mission(2)
            if promotion:
                show_notice(promotion, "success")

    if st.session_state.get("mission2_complete"):
        show_graph(
            student_heights,
            "네 그래프와 실제 지형 비교",
            "sonar_comparison",
            comparison=SONAR_TERRAIN,
        )
        st.button(
            "다음 작전으로",
            key="to_mission3",
            type="primary",
            on_click=lambda: st.session_state.update(stage=3),
        )

elif st.session_state.stage == 3:
    st.header("🛟 작전 3: 암초 찾기")
    st.write("선이 가장 가파르게 변한 곳을 찾아라. 가장 높은 곳과는 다를 수도 있다!")
    show_graph(REEF_TERRAIN, "새 해저 지형", "reef_graph")

    segment_labels = [f"{point}→{point + 1}번" for point in range(1, 8)]
    changes = [
        abs(REEF_TERRAIN[index] - REEF_TERRAIN[index - 1])
        for index in range(1, len(REEF_TERRAIN))
    ]
    steepest_segment = int(np.argmax(changes)) + 1
    highest_point = int(np.argmax(REEF_TERRAIN)) + 1
    highest_point_segment = {
        highest_point - 1,
        highest_point,
    }

    st.subheader("1. 가장 크게 변한 구간 찾기")
    if (
        "reef_segment_answer" not in st.session_state
        and "reef_segment_answer_draft" in st.session_state
    ):
        st.session_state.reef_segment_answer = st.session_state.reef_segment_answer_draft
    reef_answer = st.radio(
        "높이 차이가 가장 큰 구간은 어디냐?",
        segment_labels,
        horizontal=True,
        key="reef_segment_answer",
    )
    st.session_state.reef_segment_answer_draft = reef_answer
    selected_segment = segment_labels.index(reef_answer) + 1
    play_sonar_button(
        f"{reef_answer} 구간 소리 듣기",
        REEF_TERRAIN[selected_segment - 1 : selected_segment + 1],
        "reef_selected_segment_audio",
    )

    if st.button("구간 확인", key="reef_segment_check"):
        if selected_segment == steepest_segment:
            st.session_state.reef_segment_complete = True
            show_notice("잘 찾았다! 여기가 가장 가파른 구간이다.", "success")
        elif selected_segment in highest_point_segment:
            lose_oxygen(
                ["reef_segment_answer", "reef_midpoint_guess"],
                [
                    "reef_segment_complete",
                    "reef_midpoint_complete",
                    "reef_segment_answer_draft",
                    "reef_midpoint_guess_draft",
                ],
            )
            show_notice(
                "가장 높은 곳과 가장 많이 변한 곳은 같을까? 선이 가장 가파른 곳을 찾아봐!",
                "warning",
            )
        else:
            lose_oxygen(
                ["reef_segment_answer", "reef_midpoint_guess"],
                [
                    "reef_segment_complete",
                    "reef_midpoint_complete",
                    "reef_segment_answer_draft",
                    "reef_midpoint_guess_draft",
                ],
            )
            show_notice("이웃한 두 지점의 높이 차이를 다시 비교해 보자.", "warning")

    if st.session_state.get("reef_segment_complete"):
        show_graph(
            REEF_TERRAIN,
            "암초가 있는 구간",
            "reef_highlight",
            highlight_segment=steepest_segment,
        )

    st.subheader("2. 고장 난 탐지기 대신 높이 예상하기")
    st.write(
        "탐지기가 4번과 5번 사이의 중간 지점을 읽지 못했네. "
        "두 지점 높이의 가운데쯤을 예상해 보아라."
    )
    st.write(f"4번은 {REEF_TERRAIN[3]}m, 5번은 {REEF_TERRAIN[4]}m다.")
    if (
        "reef_midpoint_guess" not in st.session_state
        and "reef_midpoint_guess_draft" in st.session_state
    ):
        st.session_state.reef_midpoint_guess = st.session_state.reef_midpoint_guess_draft
    predicted_height = st.number_input(
        "중간 지점의 높이 예상 (m)",
        min_value=0,
        max_value=100,
        step=5,
        key="reef_midpoint_guess",
        disabled=st.session_state.get("reef_midpoint_complete", False),
    )
    st.session_state.reef_midpoint_guess_draft = predicted_height
    if st.button("예상 높이 확인", key="reef_midpoint_check"):
        midpoint_height = (REEF_TERRAIN[3] + REEF_TERRAIN[4]) / 2
        if abs(predicted_height - midpoint_height) <= 5:
            st.session_state.reef_midpoint_complete = True
            show_notice("좋은 예상이다! 가운데 높이에 가까워.", "success")
        else:
            lose_oxygen(
                ["reef_segment_answer", "reef_midpoint_guess"],
                [
                    "reef_segment_complete",
                    "reef_midpoint_complete",
                    "reef_segment_answer_draft",
                    "reef_midpoint_guess_draft",
                ],
            )
            show_notice("두 높이의 가운데는 얼마쯤일까? 다시 계산해 보자.", "warning")

    if (
        st.session_state.get("reef_segment_complete")
        and st.session_state.get("reef_midpoint_complete")
    ):
        finish_mission(3)
        st.session_state.collected_terrains[3] = list(REEF_TERRAIN)
        promotion = promote_after_mission(3)
        if promotion:
            show_notice(promotion, "success")
        st.button(
            "다음 작전으로",
            key="to_mission4",
            type="primary",
            on_click=lambda: st.session_state.update(stage=4),
        )

elif st.session_state.stage == 4:
    st.header("🧭 작전 4: 항로 결정")
    st.write("가장 가파른 구간의 높이 변화가 더 작은 항로가 안전하다.")
    route_columns = st.columns(2)
    for column, (route_name, heights) in zip(route_columns, ROUTE_TERRAINS.items()):
        with column:
            show_graph(heights, route_name, f"{route_name}_graph")
            play_sonar_button(
                f"{route_name} 소리 듣기", heights, f"{route_name}_audio"
            )

    safest_route = min(
        ROUTE_TERRAINS,
        key=lambda route: max(
            abs(right - left)
            for left, right in zip(ROUTE_TERRAINS[route], ROUTE_TERRAINS[route][1:])
        ),
    )
    if "route_answer" not in st.session_state and "route_answer_draft" in st.session_state:
        st.session_state.route_answer = st.session_state.route_answer_draft
    selected_route = st.radio(
        "어느 항로가 더 안전하냐?",
        list(ROUTE_TERRAINS),
        horizontal=True,
        key="route_answer",
    )
    st.session_state.route_answer_draft = selected_route
    if (
        "captain_report_input" not in st.session_state
        and "captain_report_input_draft" in st.session_state
    ):
        st.session_state.captain_report_input = st.session_state.captain_report_input_draft
    report = st.text_area(
        "함장에게 이유도 함께 보고하라",
        key="captain_report_input",
        placeholder="예: 항로 B는 이웃한 지점 사이의 높이 변화가 더 작습니다.",
    )
    st.session_state.captain_report_input_draft = report

    if st.button("함장에게 보고하기", type="primary", key="route_report"):
        if not report.strip():
            show_notice("어느 항로가 왜 안전한지 보고 내용을 적어라.", "warning")
        elif selected_route == safest_route:
            st.session_state.captain_report = report.strip()
            finish_mission(4)
            st.session_state.collected_terrains[4] = list(
                ROUTE_TERRAINS[selected_route]
            )
            st.session_state.mission4_promotion = promote_after_mission(4)
            st.session_state.stage = 5
            st.rerun()
        else:
            lose_oxygen(
                ["route_answer", "captain_report_input"],
                ["route_answer_draft", "captain_report_input_draft"],
            )
            show_notice("두 항로에서 가장 가파른 곳을 비교해 볼까?", "warning")

elif st.session_state.stage == 5:
    st.header("🎉 작전 완료")
    st.balloons()
    promotion = st.session_state.pop("mission4_promotion", None)
    if promotion:
        show_notice(promotion, "success")
    show_notice(
        f"축하한다, {st.session_state.crew_name} 승무원! "
        "안전한 항로를 찾아 바닷속 지도를 완성했다.",
        "success",
    )
    st.subheader("함장에게 보낸 보고")
    st.write(st.session_state.get("captain_report", "보고 내용이 없네."))
    terrain_collection = st.session_state.collected_terrains
    if all(mission in terrain_collection for mission in range(1, 5)):
        completed_heights = [
            height
            for mission in range(1, 5)
            for height in terrain_collection[mission]
        ]
        st.plotly_chart(
            make_completed_map(completed_heights),
            width="stretch",
            key="completed_terrain_map",
        )
        play_sonar_button(
            "완성된 지도 소리로 듣기",
            completed_heights,
            "completed_map_audio",
        )
    else:
        show_notice("모든 작전의 지형 자료를 모으면 완성된 지도를 볼 수 있다.", "info")
    st.subheader("다음 메뉴")
    st.write("네가 만든 해저 지형의 소리를 친구에게 들려주고 모양을 맞혀 보게 하자.")
    if st.button("나만의 해저 지형 만들기", type="primary", key="to_custom_terrain"):
        st.session_state.stage = 6
        st.rerun()

elif st.session_state.stage == 6:
    st.header("🎧 나만의 해저 지형 만들기")
    st.write(
        "8개 지점의 높이를 정하고 먼저 소리를 들려줘라. "
        "친구가 모양을 맞히면 그래프를 공개하자!"
    )
    custom_columns = st.columns(4)
    custom_heights = []
    saved_custom_heights = st.session_state.get("custom_terrain_heights", [0] * 8)
    for index, point in enumerate(POINTS):
        with custom_columns[index % 4]:
            widget_key = f"custom_terrain_height_{point}"
            if widget_key not in st.session_state:
                st.session_state[widget_key] = saved_custom_heights[index]
            height = st.number_input(
                f"{point}번 지점 높이 (m)",
                min_value=0,
                max_value=100,
                step=10,
                key=f"custom_terrain_height_{point}",
            )
        custom_heights.append(height)
    st.session_state.custom_terrain_heights = custom_heights

    play_sonar_button("내 지형 소리 들려주기", custom_heights, "custom_terrain_audio")
    if st.button("그래프 공개", type="primary", key="reveal_custom_graph"):
        st.session_state.custom_graph_snapshot = custom_heights.copy()

    if st.session_state.custom_graph_snapshot == custom_heights:
        show_graph(custom_heights, "나만의 해저 지형", "custom_terrain_graph")
    elif st.session_state.custom_graph_snapshot is not None:
        show_notice(
            "높이가 바뀌었네. 친구가 다시 맞히면 그래프를 공개하자!",
            "info",
        )

oxygen_icons = "🫧" * st.session_state.oxygen + "◯" * (5 - st.session_state.oxygen)
oxygen_gauge.markdown(f"산소 게이지: {oxygen_icons} ({st.session_state.oxygen}/5)")
