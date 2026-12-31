"""PingWorth demo.  streamlit run app/app.py"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pingworth.compare import WORLDS  # noqa: E402
from pingworth.value import BANDS, MOST, learn, make_plan, pilot  # noqa: E402
from pingworth.world import DAYS, KINDS, NONE, PILOT_DAYS, Log, Users, World, run  # noqa: E402

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#c2c2c2"
st.set_page_config(page_title="PingWorth", page_icon="🔔", layout="wide")
st.title("🔔 PingWorth")
st.markdown("**Is this notification worth sending?** It weighs the visit you gain today against the chance of losing the user for good.")
st.caption("The users are made up, so the true effect of every ping is known.")
tab_send, tab_score = st.tabs(["Send it or not?", "How good is it?"])


def tidy(fig: go.Figure, title: str, height: int) -> go.Figure:
    fig.update_layout(
        title=title,
        height=height,
        plot_bgcolor="#ffffff",
        font_color="#191919",
        margin={"l": 10, "r": 30, "t": 50, "b": 10},
        legend={"orientation": "h", "y": -0.2},
    )
    fig.update_xaxes(gridcolor="#e7e7e7", zeroline=False)
    fig.update_yaxes(gridcolor="#e7e7e7", zeroline=False)
    return fig


def bars(values: pd.Series, title: str, main: str, fmt: str, height: int = 280) -> None:
    fig = go.Figure(
        go.Bar(
            x=values,
            y=values.index,
            orientation="h",
            width=0.6,
            marker_color=[BLUE if i == main else GREY for i in values.index],
            text=[format(v, fmt) for v in values],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}: %{text}<extra></extra>",
        )
    )
    tidy(fig, title, height)
    low, high = min(values.min(), 0), max(values.max(), 0)
    room = (high - low) * 0.15
    fig.update_xaxes(range=[low - (room if low < 0 else 0), high + room], tickformat=".0%" if "%" in fmt else None)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    st.plotly_chart(fig, width="stretch")


@st.cache_data(show_spinner="Running a three-week pilot on 20,000 made-up users")
def pilot_and_plan(world: str):
    rng, w, log = np.random.default_rng(1), World(**WORLDS[world]), Log()
    run(w, Users.make(rng, 20_000), pilot, rng, PILOT_DAYS, log)
    m = learn(log)
    return m, make_plan(m, DAYS)


with tab_send:
    a, b, c, d = st.columns(4)
    who = BANDS.index(a.selectbox("Visits in the last 14 days", BANDS, index=4))
    recent = b.slider("Pings in the last 7 days", 0, MOST, 2)
    kind = KINDS.index(c.selectbox("Kind of ping", KINDS, index=0))
    world = d.selectbox("What the users are like", list(WORLDS))
    m, plan = pilot_and_plan(world)
    worth, price = plan.worth[DAYS, who, recent, kind], plan.price[DAYS, who, recent, kind]
    best = plan.choice[DAYS, who, recent]
    gain = m.lift[who, recent, kind]
    if worth > 0:
        better = f" A **{KINDS[best].lower()}** would be worth more to this person." if best not in (NONE, kind) else ""
        st.success(
            f"**Send it.** 1,000 of these pings add about {1000 * worth:.0f} visits over the next 90 days, after counting the people lost.{better}"
        )
    else:
        other = (
            f" A **{KINDS[best].lower()}** would be worth sending instead." if best != NONE else " No kind of ping is worth it for this person today."
        )
        st.warning(f"**Don't send it.** 1,000 of these pings lose about {-1000 * worth:.0f} visits over the next 90 days.{other}")
    left, right_side = st.columns(2)
    with left:
        parts = pd.Series(
            {
                "Extra visits today": gain,
                "Lost with people who switch off": -price,
                "Tires people for later pings": worth - gain + price,
                "Left over": worth,
            }
        )
        bars(1000 * parts, "Visits for each 1,000 pings", "Left over", "+.0f", 330)
    with right_side:
        by = pd.DataFrame({"opened": m.opens[:, kind], "extra": m.extra[:, kind]}, index=BANDS)
        fig = go.Figure()
        fig.add_bar(x=by.index, y=by["opened"], name="Opened", marker_color=GREY, hovertemplate="%{x}: %{y:.1%} opened<extra></extra>")
        fig.add_bar(
            x=by.index,
            y=by["extra"],
            name="Visits that would not have happened",
            marker_color=BLUE,
            hovertemplate="%{x}: %{y:.1%} extra<extra></extra>",
        )
        tidy(fig, "Opens flatter your most active users", 330)
        fig.update_layout(legend_y=1.12)
        fig.update_yaxes(tickformat=".0%")
        fig.update_xaxes(title="Visits in the last 14 days")
        st.plotly_chart(fig, width="stretch")
    st.subheader("The full plan")
    grid = pd.DataFrame(
        [["No ping" if k == NONE else KINDS[k] for k in row[:5]] for row in plan.choice[DAYS]],
        index=pd.Index(BANDS, name="Last 14 days"),
        columns=["No pings this week", "1 ping", "2 pings", "3 pings", "4 pings"],
    )
    st.dataframe(grid.reset_index(), hide_index=True, width="stretch")
    st.caption("Messages people asked for, such as order updates and security codes, are outside this. Always send those.")

with tab_score:
    res = pd.read_csv(ROOT / "data/results.csv")
    pick = st.selectbox("Test", list(WORLDS), key="score")
    r = res[res["world"] == pick].set_index("rule")
    st.markdown("Each rule ran for 90 days on the same 20,000 users, ten times over. None of them were in the pilot.")
    bars(r["extra"].drop("No pings at all"), "Extra visits per user in 90 days, against no pings", "PingWorth", "+.2f")
    show = r[["extra", "sent", "opens", "reachable", "left"]].mul([1, 1, 100, 100, 100]).reset_index()
    show.columns = ["Rule", "Extra visits per user", "Pings per user", "Opened", "Still reachable", "Deleted the app"]
    st.dataframe(
        show,
        hide_index=True,
        width="stretch",
        column_config={
            "Extra visits per user": st.column_config.NumberColumn(format="%+.2f"),
            "Pings per user": st.column_config.NumberColumn(format="%.0f"),
            **{k: st.column_config.NumberColumn(format="%.1f%%") for k in ("Opened", "Still reachable", "Deleted the app")},
        },
    )
    st.markdown(
        "- **A simple cap is hard to beat on visits.** Up to three a week brings about the same number. "
        "PingWorth gets there with fewer pings and fewer lost users.\n"
        "- **It needs a random pilot.** Without one, nobody knows which visits would have happened anyway.\n"
        "- **How people react is my assumption.** Use the tests above to see how much the answer moves."
    )
