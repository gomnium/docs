(() => {
// Both tracks share one actor. The most recently entered track takes over.
const tracks = new Map();
let activeTrack;
const observer = new IntersectionObserver(entries => {
  const entering = [];
  for (const entry of entries) {
    const track = tracks.get(entry.target);
    const visible = entry.isIntersecting && entry.intersectionRatio >= .12;
    if (visible && !track.visible) entering.push(entry.target);
    track.visible = visible;
  }
  const next = entering.at(-1) || (tracks.get(activeTrack)?.visible && activeTrack)
    || [...tracks.keys()].find(element => tracks.get(element).visible);
  if (next === activeTrack) return;
  if (activeTrack) tracks.get(activeTrack).activate(false);
  activeTrack = next;
  if (next) tracks.get(next).activate(true);
}, {threshold: [0, .12]});

function registerTrack(element, activate) {
  tracks.set(element, {activate, visible:false});
  observer.observe(element);
}

// Rotate the whole arm at its shoulder. The cable and plug keep their proportions.
function swingProbeArm(arm, phase) {
  arm.setAttribute("transform", `rotate(${3 * Math.sin(phase)} 24 26)`);
}

(() => {
  const track = document.querySelector(".robot-track");
  if (!track) return;
  const robot = track.querySelector(".rail-robot");
  const mark = track.querySelector(".rolling-mark");
  const upper = robot.querySelector(".robot-upper");
  const arm = robot.querySelector(".robot-arm");
  const legs = robot.querySelectorAll(".robot-leg-back, .robot-leg-front");
  const stripe = track.parentElement.querySelector(".cassette-stripes i");
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  const picker = track.querySelector("select");
  const probeArm = robot.querySelector(".probe-arm");
  const windowElement = track.querySelector(".robot-window");
  const sleeve = robot.querySelector(".sleeve-outline");
  const glove = robot.querySelector(".glove");
  let playing = !motion.matches;
  let visible = false;
  let frame, lastTime, road;
  let markPos = -8;
  let markSpeed = 0, botPos, botSpeed = 0, spin = 0, gait = 0;
  let pushTime = 0, recovery = 0;
  const pushDuration = .36;

  function measure() {
    const { width, height } = stripe.getBoundingClientRect();
    const radius = Math.max(1, Math.min(width, height, parseFloat(getComputedStyle(stripe).borderTopRightRadius)));
    road = {
      top: track.querySelector(".robot-window").clientHeight - height,
      turn: width - radius, radius, end: width - radius + Math.PI * radius / 2 + height - radius,
      wheelRadius: mark.clientWidth * .48,
      reach: mark.clientWidth * .48 + robot.clientWidth * (picker.value === "probe" ? 25 / 42 : .43)
    };
    if (botPos === undefined) reset();
    draw();
  }

  function reset() {
    markPos = motion.matches ? Math.max(road.reach + 8, road.turn * .26) : -road.wheelRadius;
    botPos = markPos - road.reach;
    markSpeed = botSpeed = spin = gait = pushTime = recovery = 0;
  }

  function slope(s) {
    return Math.max(0, Math.min(Math.PI / 2, (s - road.turn) / road.radius));
  }
  function point(s) {
    const angle = slope(s);
    return {
      angle,
      x: Math.min(s, road.turn) + road.radius * Math.sin(angle),
      y: road.top + road.radius * (1 - Math.cos(angle)) +
        Math.max(0, s - road.turn - road.radius * Math.PI / 2)
    };
  }

  function advance(dt) {
    const chasing = slope(markPos) > .18;
    recovery = Math.max(0, recovery - dt);
    if (!chasing && pushTime <= 0 && !recovery && markPos - botPos <= road.reach + 1) {
      pushTime = pushDuration;
      recovery = 1.65;
    }
    const pushing = pushTime > 0 && !chasing;
    const thrust = pushing ? 330 * Math.sin(Math.PI * pushTime / pushDuration) : 0;
    // Tangential gravity accelerates the mark through the bend; drag slows it on the flat.
    markSpeed = Math.max(0, markSpeed + (thrust + 405 * Math.sin(slope(markPos)) - 37 - .23 * markSpeed) * dt);
    markPos += markSpeed * dt;
    spin += markSpeed * dt / road.wheelRadius;
    pushTime = Math.max(0, pushTime - dt);

    const previous = botPos;
    if (pushing) {
      botPos = markPos - road.reach;
      botSpeed = markSpeed;
    } else {
      const target = chasing ? 124 : recovery > .95 ? 17 : 72;
      botSpeed += (target - botSpeed) * Math.min(1, dt * 7);
      botPos = Math.min(markPos - road.reach, botPos + botSpeed * dt);
    }
    gait += Math.max(0, botPos - previous) / (chasing ? 5 : 6);
    if (botPos > road.end + robot.clientWidth + 32) {
      markPos = -road.wheelRadius;
      botPos = markPos - road.reach;
      markSpeed = botSpeed = spin = gait = pushTime = recovery = 0;
    }
  }

  function draw() {
    const ball = point(markPos);
    // A six-sided mark rides a little higher on a corner than on a flat face.
    const sector = Math.PI / 3;
    const phase = ((spin + sector / 2) % sector) - sector / 2;
    const support = road.wheelRadius * Math.cos(phase);
    const cx = ball.x + support * Math.sin(ball.angle);
    const cy = ball.y - support * Math.cos(ball.angle);
    mark.style.transform = 'translate(' + cx + 'px,' + cy + 'px) translate(-50%,-50%) rotate(' + (spin + ball.angle) + 'rad)';

    const bot = point(botPos);
    const chasing = slope(markPos) > .18;
    const effort = pushTime > 0 && !chasing ? Math.sin(Math.PI * pushTime / pushDuration) : 0;
    const scale = robot.clientWidth / 42;
    const wave = Math.sin(gait * .38);
    const stride = chasing ? 6.5 : 4;
    const bob = Math.abs(Math.sin(gait)) * (chasing ? 1.6 : .65);
    robot.style.transform = 'translate(' + bot.x + 'px,' + (bot.y - bob) + 'px) translate(-50%,-100%) rotate(' + bot.angle + 'rad)';
    if (picker.value === "probe") {
      const hover = (3 + 1.2 * wave) * scale;
      robot.style.transform = `translate(${bot.x}px,${bot.y - hover}px) translate(-50%,-100%) rotate(${bot.angle}rad)`;
      swingProbeArm(probeArm, gait * .38);
    }
    upper.setAttribute('transform' , 'rotate(' + (chasing ? 10 : effort * 10) + ' 19 28)');
    const handX = pushTime > 0 && !chasing ? 37 : 27 + Math.sin(gait) * 4;
    const handY = chasing ? 20 : 19;
    const sleevePath = `M22 22 Q26 25 ${handX} ${handY}`;
    sleeve.setAttribute("d", sleevePath);
    arm.setAttribute("d", sleevePath);
    glove.setAttribute("transform", `translate(${handX} ${handY})`);
    legs.forEach((leg, index) => {
      const step = gait + index * Math.PI;
      const footX = 19 + stride * Math.sin(step);
      const footY = 37 - Math.max(0, Math.cos(step)) * (chasing ? 4 : 2);
      leg.setAttribute('d', 'M19 27 L' + (footX + 2.5) + ' 31 L' + footX + ' ' + footY + 'h3');
    });
  }

  function tick(now) {
    // Substeps keep contact and separate motion consistent at different refresh rates.
    let remaining = lastTime === undefined ? 0 : Math.min((now - lastTime) / 1000, .08);
    lastTime = now;
    while (remaining > 0) {
      const dt = Math.min(remaining, 1 / 120);
      advance(dt);
      remaining -= dt;
    }
    draw();
    frame = requestAnimationFrame(tick);
  }
  function updatePlayback() {
    cancelAnimationFrame(frame);
    lastTime = undefined;
    if (playing && visible && !document.hidden) frame = requestAnimationFrame(tick);
  }
  function selectCharacter() {
    document.documentElement.dataset.railActor = picker.value;
  }
  selectCharacter();
  track.hidden = false;
  measure();
  new ResizeObserver(measure).observe(track);
  registerTrack(windowElement, active => {
    visible = active;
    reset();
    draw();
    windowElement.toggleAttribute("data-active", active);
    updatePlayback();
  });
  picker.addEventListener("change", () => {
    selectCharacter();
    botPos = undefined;
    measure();
    updatePlayback();
  });
  motion.addEventListener("change", () => {
    playing = !motion.matches;
    reset();
    draw();
    updatePlayback();
  });
  document.addEventListener("visibilitychange", updatePlayback);
  updatePlayback();
})();
(() => {
  const section = document.querySelector("#coverage");
  const rail = section.querySelector(".cassette-stripes i:last-child");
  const scene = section.querySelector(".coverage-slide");
  const astronaut = scene.querySelector(".footer-agent");
  const logo = scene.querySelector(".footer-logo");
  const picker = document.querySelector(".actor-picker");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const probeArm = astronaut.querySelector(".probe-arm");
  const back = astronaut.querySelector(".robot-leg-back");
  const front = astronaut.querySelector(".robot-leg-front");
  const sleeve = astronaut.querySelector(".sleeve-outline");
  const arm = astronaut.querySelector(".robot-arm");
  const glove = astronaut.querySelector(".glove");
  let geometry, frame, last, visible = false, playing = !reduced.matches;
  let time = reduced.matches ? 3.8 : 0;
  const clamp = n => Math.min(1, Math.max(0, n));
  const ease = n => { n = clamp(n); return n * n * (3 - 2 * n); };

  function measure() {
    const rect = rail.getBoundingClientRect();
    const style = getComputedStyle(rail);
    const stroke = parseFloat(style.borderTopWidth);
    const outer = Math.min(parseFloat(style.borderTopRightRadius), rect.width, rect.height);
    const radius = Math.max(1, outer - stroke);
    const turnX = rect.width - outer;
    const turnY = rect.bottom - scene.getBoundingClientRect().top - outer;
    const scale = document.querySelector(".rail-robot").clientWidth / 42;
    const arcEnd = turnY + Math.PI * radius / 2;
    geometry = {radius, turnX, turnY, scale, arcEnd};
    draw();
  }

  // Follow the inside edge of the mirrored orange border in CSS pixels.
  function point(distance) {
    const {turnX, turnY, radius, arcEnd} = geometry;
    if (distance < turnY) return {x:turnX + radius, y:distance, angle:-Math.PI / 2};
    const t = Math.min(Math.PI / 2, (distance - turnY) / radius);
    return {x:turnX + radius * Math.cos(t) - Math.max(0, distance - arcEnd),
            y:turnY + radius * Math.sin(t), angle:t - Math.PI / 2};
  }

  function draw() {
    const {scale, arcEnd, turnX} = geometry;
    const rest = arcEnd + turnX * .25;
    const wheel = 16 * scale;
    const gap = wheel + (picker.value === "probe" ? 26 : 15) * scale;
    const start = -65 * scale;
    const startPush = 3.75;
    const beat = 1.15;
    const pulses = Math.max(2, Math.ceil((turnX * .75 + 72 * scale) / (52 * scale)));
    const duration = startPush + pulses * beat + .35;
    time %= duration;
    // The logo leads into the turn, coasts to a stop, then receives one shove per step.
    const arrival = ease(time / 2);
    const catchUp = ease((time - .65) / 2.45);
    const progress = Math.min(pulses, Math.max(0, (time - startPush) / beat));
    const phase = progress % 1;
    const coast = ease(phase / .80);
    const runout = turnX * .75 + 72 * scale;
    const pushTravel = runout * (Math.floor(progress) + coast) / pulses;
    const logoS = start + (rest + gap - start) * arrival + pushTravel;
    const actorS = start + (rest - start) * catchUp + pushTravel
      - Math.sin(Math.PI * phase) * 2.3 * scale;
    const ball = point(logoS);
    const spin = -(logoS - rest - gap) / wheel;
    const rollHeight = wheel * Math.cos(((Math.abs(spin) + Math.PI/6) % (Math.PI/3)) - Math.PI/6);
    logo.setAttribute("transform", `translate(${ball.x + rollHeight*Math.sin(ball.angle)} ${ball.y - rollHeight*Math.cos(ball.angle)}) rotate(${(spin + ball.angle)*180/Math.PI}) scale(${2*wheel/67}) translate(-31 -33.5)`);

    const p = point(actorS);
    const standing = ease((time - 2.8) / .85);
    const tumble = 90 * (1 - ease((time - .90) / 1.45));
    const tilt = p.angle*180/Math.PI - tumble - 17*(1-standing)*ease((time-1.6)/.9);
    const step = Math.sin(progress * Math.PI * 4);
    const stride = 4.5 * step;
    const effort = Math.sin(Math.PI * clamp(phase/.65));
    // Pivot around the body during the flip, and plant the boots during the shove.
    const height = (13 + 5.3*standing + .65*Math.abs(step)) * scale;
    astronaut.setAttribute("transform", `translate(${p.x+height*Math.sin(p.angle)} ${p.y-height*Math.cos(p.angle)}) rotate(${tilt}) scale(${-scale} ${scale}) translate(-20 -19)`);
    if (picker.value === "probe") {
      const hover = (17 + standing * (1.7 + .7 * Math.sin(time*4))) * scale;
      const x = p.x + hover * Math.sin(p.angle);
      const y = p.y - hover * Math.cos(p.angle);
      const pose = `translate(${x} ${y}) rotate(${tilt}) scale(${-scale} ${scale}) translate(-20 -19)`;
      astronaut.setAttribute("transform", pose);
      swingProbeArm(probeArm, time * 4);
      return;
    }
    const tuck = 1 - standing;
    front.setAttribute("d", `M19 27l${3+6*tuck} 4L${18 + stride + 11*tuck} ${36 - 3*tuck - Math.max(0,step)*2}h3`);
    back.setAttribute("d", `M18 27l${-1-3*tuck} 4L${17 - stride + 4*tuck} ${36 - 4*tuck - Math.max(0,-step)*2}h3`);
    const handX = 34.8 + effort * 1.8 - tuck * 4;
    const handY = 20 + 3*tuck;
    const d = `M22 22 Q28 ${25+tuck*2} ${handX} ${handY}`;
    sleeve.setAttribute("d",d);
    arm.setAttribute("d",d);
    glove.setAttribute("transform",`translate(${handX} ${handY})`);
  }

  function tick(now) {
    if (last !== undefined) time += Math.min((now-last)/1000, .08);
    last = now;
    draw();
    frame = requestAnimationFrame(tick);
  }
  function playback() {
    cancelAnimationFrame(frame);
    last = undefined;
    if (playing && visible && !document.hidden) frame = requestAnimationFrame(tick);
  }
  reduced.addEventListener("change", () => {
    playing = !reduced.matches;
    if (!playing) { time = 3.8; draw(); }
    playback();
  });
  picker.addEventListener("change", () => { time = reduced.matches ? 3.8 : 0; draw(); });
  document.addEventListener("visibilitychange",playback);
  measure();
  new ResizeObserver(measure).observe(rail);
  registerTrack(scene, active => {
    visible = active;
    time = reduced.matches ? 3.8 : 0;
    draw();
    scene.toggleAttribute("data-active", active);
    playback();
  });
  playback();
})();

})();
