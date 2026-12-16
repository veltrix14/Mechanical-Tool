"""Render the truss course fast: every part at the same time, then one video.

Manim renders a scene on one processor core, frame after frame. The course
is split into scenes (COURSE_SCENES in truss_lessons.py); this script starts
one Manim per scene at the same time (as many as there are cores), each in its
own media folder (two Manims writing the same LaTeX file at once would break
it), and then joins the videos in the order of the course. The whole course
then takes about as long as its longest chapter.

Run from the project folder (Manim reads manim.cfg there):

    .mechanics_tool\\Scripts\\python.exe examples\\render_course.py
    .mechanics_tool\\Scripts\\python.exe examples\\render_course.py --quality h
    .mechanics_tool\\Scripts\\python.exe examples\\render_course.py Chapter3Joints

The last one renders only that chapter again and joins it with the videos of
the others from before. The course is written to media/course/truss_course.mp4.

Manim keeps the pieces of a scene and does not render an unchanged one again,
but it does not notice changes inside mechanim: after changing the library,
add --fresh.
"""

import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import av

HERE = Path(__file__).resolve().parent
LESSONS = HERE / "truss_lessons.py"
OUT = Path("media") / "course"

sys.path.insert(0, str(HERE))
from truss_lessons import COURSE_SCENES


def render(scene, quality, fresh, config_file):
    """Render one scene with Manim in a process of its own.

    Args:
        scene: the scene's name, e.g. "Chapter3Joints".
        quality: "l", "m", "h", "p" or "k" (Manim's -q), or None for manim.cfg's.
        fresh: True renders everything again (after a change in mechanim).
        config_file: a Manim config file with the settings for all scenes.

    Returns:
        (scene, ok, seconds, log file).
    """
    media = OUT / scene
    media.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, "-m", "manim", "render", str(LESSONS), scene,
               "--media_dir", str(media), "--config_file", str(config_file)]
    if quality:
        command.append(f"-q{quality}")
    if fresh:
        command.append("--disable_caching")
    log = media / "render.log"
    start = time.time()
    with open(log, "w", encoding="utf-8") as output:
        result = subprocess.run(command, stdout=output, stderr=subprocess.STDOUT)
    return scene, result.returncode == 0, time.time() - start, log


def latest_video(scene):
    """Return the newest video of a scene (Manim puts it under media/course/<scene>/videos), or None."""
    videos = [path for path in (OUT / scene / "videos").rglob(f"{scene}.mp4") if "partial_movie_files" not in path.parts]
    return max(videos, key=lambda path: path.stat().st_mtime) if videos else None


def join_videos(parts, target):
    """Join videos one after another into one file, without encoding them again.

    The parts come from Manim with the same settings (codec, size, frame rate),
    so their packets are copied as they are; only their times move on by the
    length of the parts before.

    Args:
        parts: the video files, in order.
        target: the file to write.
    """
    with av.open(str(parts[0])) as first:
        template = first.streams.video[0]
        with av.open(str(target), "w") as output:
            stream = output.add_stream_from_template(template)
            offset = 0
            for part in parts:
                with av.open(str(part)) as source:
                    video = source.streams.video[0]
                    end = offset
                    for packet in source.demux(video):
                        if packet.dts is None:
                            continue
                        # the times of this part start where the one before ended
                        packet.pts += offset
                        packet.dts += offset
                        end = max(end, packet.pts + (packet.duration or 0))
                        packet.stream = stream
                        output.mux(packet)
                    offset = end


def main():
    parser = argparse.ArgumentParser(description="Render the truss course on all cores and join it into one video.")
    parser.add_argument("scenes", nargs="*", help="only these scenes (default: the whole course)")
    parser.add_argument("--quality", choices=list("lmhpk"), help="Manim's quality (default: manim.cfg's)")
    parser.add_argument("--fresh", action="store_true", help="render everything again (after changing mechanim)")
    parser.add_argument("--jobs", type=int, default=os.cpu_count(), help="scenes at the same time (default: all cores)")
    args = parser.parse_args()

    scenes = args.scenes or COURSE_SCENES
    unknown = [scene for scene in scenes if scene not in COURSE_SCENES]
    if unknown:
        sys.exit(f"not a scene of the course: {unknown}; the scenes are {COURSE_SCENES}")

    # the settings for every scene: those of manim.cfg (Manim reads only the file given here,
    # not manim.cfg as well), without a player window per scene
    OUT.mkdir(parents=True, exist_ok=True)
    settings = Path("manim.cfg").read_text(encoding="utf-8") if Path("manim.cfg").exists() else "[CLI]\n"
    lines = [line for line in settings.splitlines() if not line.replace(" ", "").startswith("preview=")]
    config_file = OUT / "render.cfg"
    config_file.write_text("\n".join(lines) + "\npreview = False\n", encoding="utf-8")

    print(f"rendering {len(scenes)} scenes, {args.jobs} at a time ...")
    start = time.time()
    failed = []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        jobs = [pool.submit(render, scene, args.quality, args.fresh, config_file) for scene in scenes]
        for job in as_completed(jobs):
            scene, ok, seconds, log = job.result()
            print(f"  {'done  ' if ok else 'FAILED'} {scene:22} {seconds:6.0f} s" + ("" if ok else f"   see {log}"))
            if not ok:
                failed.append(scene)
    print(f"all scenes: {time.time() - start:.0f} s")
    if failed:
        sys.exit(f"not joined, these scenes failed: {failed}")

    # the course in its order, from the newest video of every scene
    parts = [latest_video(scene) for scene in COURSE_SCENES]
    missing = [scene for scene, part in zip(COURSE_SCENES, parts) if part is None]
    if missing:
        sys.exit(f"not joined: no video yet of {missing} (render them first)")
    sizes = {(av.open(str(part)).streams.video[0].width, av.open(str(part)).streams.video[0].height) for part in parts}
    if len(sizes) > 1:
        sys.exit(f"not joined: the scenes were rendered in different qualities {sizes}; render all with one --quality")
    target = OUT / "truss_course.mp4"
    join_videos(parts, target)
    print(f"the course: {target}")


if __name__ == "__main__":
    main()
