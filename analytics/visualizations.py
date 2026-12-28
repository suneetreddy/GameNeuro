"""Headless Matplotlib charts, rendered only on demand."""
from io import BytesIO
import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg


def render(figure):
    figure.patch.set_facecolor("#101b30")
    colors = ("#39ebf5", "#f8379d", "#a888ff")
    for ax in figure.axes:
        ax.set_facecolor("#17243b")
        ax.tick_params(colors="#b8cce0")
        ax.title.set_color("#e9f5ff")
        ax.xaxis.label.set_color("#b8cce0")
        ax.yaxis.label.set_color("#b8cce0")
        for spine in ax.spines.values():
            spine.set_color("#405571")
        for i, line in enumerate(ax.lines):
            line.set_color(colors[i % len(colors)])
        for i, patch in enumerate(ax.patches):
            patch.set_facecolor(colors[i % len(colors)])
        legend = ax.get_legend()
        if legend:
            legend.get_frame().set_facecolor("#17243b")
            for text in legend.get_texts():
                text.set_color("#e9f5ff")
    stream = BytesIO()
    FigureCanvasAgg(figure).print_png(stream)
    return stream.getvalue()


def training_chart(frame):
    if frame.empty or not {"episode", "reward", "epsilon", "visited_states"}.issubset(frame.columns):
        return None
    fig = Figure(figsize=(10, 6), layout="constrained")
    axes = fig.subplots(2, 3).ravel()
    x = frame.episode
    axes[0].plot(x, frame.reward, alpha=.5, label="Episode")
    axes[0].plot(x, frame.reward.rolling(5, min_periods=1).mean(), label="5 episode mean")
    axes[0].set_title("Reward")
    axes[0].legend(fontsize=7)
    axes[1].plot(x, (frame.winner == "win").expanding().mean())
    axes[1].set_title("Cumulative win rate")
    axes[2].plot(x, frame.epsilon)
    axes[2].set_title("Exploration")
    axes[3].plot(x, frame.visited_states)
    axes[3].set_title("Visited states")
    axes[4].plot(x, frame.damage_dealt, label="Dealt")
    axes[4].plot(x, frame.damage_received, label="Received")
    axes[4].set_title("Damage")
    axes[4].legend(fontsize=7)
    axes[5].plot(x, frame.duration)
    axes[5].set_title("Episode seconds")
    return render(fig)


def movement_chart(frame):
    if frame.empty:
        return None
    fig = Figure(figsize=(8, 4), layout="constrained")
    ax = fig.subplots()
    bins = np.linspace(90, 1190, 23)
    ax.hist(frame.player_x, bins=bins, alpha=.6, label="Player")
    ax.hist(frame.opponent_x, bins=bins, alpha=.6, label="Opponent")
    ax.set(xlabel="Horizontal arena position", ylabel="Samples", title="Horizontal occupancy")
    ax.legend()
    return render(fig)


def evaluation_chart(frame):
    if frame.empty:
        return None
    fig = Figure(figsize=(7, 4), layout="constrained")
    ax = fig.subplots()
    ax.bar(frame.index, frame.win_rate)
    ax.set(ylim=(0, 1), ylabel="Win fraction", title="AI evaluation")
    return render(fig)


def player_chart(frame):
    if frame.empty:
        return None
    fig = Figure(figsize=(8, 4), layout="constrained")
    a, b = fig.subplots(1, 2)
    a.bar(["Punch", "Kick", "Special"], [frame.punches.sum(), frame.kicks.sum(), frame.specials.sum()])
    a.set_title("Attack activations")
    ordered = frame.sort_values("timestamp")
    b.plot(range(1, len(ordered)+1), (ordered.winner == "player").astype(float).rolling(5, min_periods=1).mean())
    b.set(ylim=(0, 1), title="Rolling win rate", xlabel="Match")
    return render(fig)
