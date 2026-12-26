import { useLayoutEffect, useRef } from "react";

export function Coast({ dark }: { dark: boolean }) {
  const ref = useRef<HTMLCanvasElement>(null);
  useLayoutEffect(() => {
    const canvas = ref.current!;
    let frame = 0;
    const observer = new ResizeObserver(() => {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(() => paint(canvas, dark));
    });
    observer.observe(canvas);
    return () => {
      observer.disconnect();
      cancelAnimationFrame(frame);
    };
  }, [dark]);
  return <canvas ref={ref} aria-hidden="true" />;
}
type Point = [number, number];
type Color = string | CanvasGradient;

// Draw the two editions from the same seed so landmarks stay put on resize.
function paint(canvas: HTMLCanvasElement, dark: boolean) {
  const w = canvas.clientWidth,
    h = canvas.clientHeight;
  if (!w || !h) return;
  const dpi = Math.min(2, window.devicePixelRatio || 1.5);
  canvas.width = Math.round(w * dpi);
  canvas.height = Math.round(h * dpi);
  const context = canvas.getContext("2d", { willReadFrequently: true });
  if (!context) return;
  const ctx = context;
  ctx.scale(canvas.width / w, canvas.height / h);
  const choose = (a: string, b: string) => (dark ? b : a);
  let seed = 415;
  function rand() {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  }
  function ink(c: Color) {
    ctx.fillStyle = c;
  }
  function box(x: number, y: number, b: number, t: number, c: Color) {
    ink(c);
    ctx.fillRect(x, y, b, t);
  }
  function polygon(list: Point[], c: Color) {
    ink(c);
    ctx.beginPath();
    list.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
    ctx.closePath();
    ctx.fill();
  }
  function stroke(list: Point[], c: string, size = 1) {
    ctx.lineWidth = size;
    ctx.strokeStyle = c;
    ctx.beginPath();
    list.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
    ctx.stroke();
  }
  function disk(x: number, y: number, r: number, c: Color) {
    ink(c);
    ctx.beginPath();
    ctx.arc(x, y, r, 0, 7);
    ctx.fill();
  }
  function gradient(
    x1: number,
    y1: number,
    x2: number,
    y2: number,
    colors: [number, string][],
  ) {
    let g = ctx.createLinearGradient(x1, y1, x2, y2);
    colors.forEach(([p, c]) => g.addColorStop(p, c));
    return g;
  }
  const wide = w > 590,
    tiny = w < 440;
  const scale = Math.min(h / 274, w / (wide ? 800 : 580));
  const horizon = h * 0.745;
  const sX = w * (wide ? 0.646 : tiny ? 0.734 : 0.67),
    sY = h * (wide ? 0.39 : 0.49),
    sunR = scale * (wide ? 40 : 35);
  box(
    0,
    0,
    w,
    h,
    gradient(0, 0, 0, horizon, [
      [0, choose("#f2ece0", "#172932")],
      [0.52, choose("#f8ead6", "#2c4653")],
      [1, choose("#ffcf9f", "#94675c")],
    ]),
  );
  box(
    0,
    0,
    w,
    horizon,
    gradient(0, 0, w, 0, [
      [0, choose("#f6f2e8", "#15272e")],
      [0.37, choose("#f8f1e6cb", "#172c35b0")],
      [0.76, choose("#f8f1e600", "#172c3500")],
    ]),
  );
  if (dark) {
    for (let j = 0; j < 90; j++)
      disk(
        w * (0.41 + 0.59 * rand()),
        rand() * horizon * 0.85,
        0.25 + rand() * 0.75,
        "#f7e9cc99",
      );
  }
  const halo = ctx.createRadialGradient(sX, sY, 0, sX, sY, sunR * 2.5);
  halo.addColorStop(0, choose("#ffbf6f88", "#ffe5ab42"));
  halo.addColorStop(1, choose("#ffbf6f00", "#ffe5ab00"));
  disk(sX, sY, sunR * 2.5, halo);
  disk(sX, sY, sunR, choose("#fc7543", "#ffedc3"));
  for (let j = 0; j < 68; j++) {
    let x = rand() * w,
      y = h * (0.06 + rand() * 0.61),
      size = rand() * w * 0.21;
    if (x < w * 0.44 && y < h * 0.56) continue;
    polygon(
      [
        [x, y],
        [x + size * 0.64, y - 1 - rand() * 2],
        [x + size, y],
        [x + size * 0.4, y + 0.8],
      ],
      choose("#fff9de60", "#ffdc991d"),
    );
  }
  const pines = (x: number, y: number, a: number, c: string) => {
    const peak = x + (rand() - 0.5) * a * 0.13;
    polygon(
      [
        [peak, y - a],
        [x - a * 0.04, y + 1],
        [x + a * 0.04, y + 1],
      ],
      c,
    );
    for (let i = 0; i < 7; i++) {
      let t = i / 7,
        b = peak * (1 - t) + x * t;
      polygon(
        [
          [b, y - a * (1 - t * 0.8)],
          [
            b - a * (0.054 + t * 0.16) * (0.7 + rand() * 0.4),
            y - a * (0.72 - t * 0.92),
          ],
          [b, y - a * (0.78 - t * 0.88)],
          [
            b + a * (0.054 + t * 0.15) * (0.7 + rand() * 0.4),
            y - a * (0.71 - t * 0.91),
          ],
        ],
        c,
      );
    }
  };
  function ridge(nodes: Point[], c: string, noise: number, trees = 0) {
    const pts: Point[] = [];
    function bisect(
      x: number,
      y: number,
      xx: number,
      yy: number,
      jitter: number,
    ) {
      if (xx - x < 1.5) {
        pts.push([x, y]);
        return;
      }
      let mx = (x + xx) / 2,
        my = (y + yy) / 2 + (rand() - 0.5) * jitter;
      bisect(x, y, mx, my, jitter * 0.62);
      bisect(mx, my, xx, yy, jitter * 0.62);
    }
    nodes.forEach(([x, y], i) => {
      if (i) {
        const [px, py] = nodes[i - 1];
        bisect(px * w, py * h, x * w, y * h, noise * scale);
      }
    });
    const bottom = nodes[nodes.length - 1][1] * h;
    polygon(
      [
        ...pts,
        [nodes[nodes.length - 1][0] * w, bottom],
        [nodes[0][0] * w, bottom],
      ],
      c,
    );
    if (trees)
      pts.forEach(([x, y], i) => {
        if (i % 2 === 0 && y < bottom - 4 && rand() > 0.25)
          pines(x, y + 2, (0.24 + rand() * 0.76) * scale * trees, c);
      });
  }
  ridge(
    [
      [0, 0.66],
      [0.11, 0.615],
      [0.24, 0.69],
      [0.39, 0.58],
      [0.46, 0.63],
      [0.56, 0.545],
      [0.655, 0.66],
      [0.72, 0.59],
      [0.84, 0.62],
      [1, 0.4],
      [1, 0.75],
    ],
    choose("#ddbb9c", "#66616b"),
    14,
  );
  ridge(
    [
      [0, 0.63],
      [0.057, 0.67],
      [0.15, 0.655],
      [0.28, 0.71],
      [0.37, 0.675],
      [0.47, 0.73],
      [0.62, 0.745],
      [0.72, 0.66],
      [0.82, 0.59],
      [0.96, 0.58],
      [1, 0.54],
      [1, 0.75],
    ],
    choose("#b1b4a1", "#465362"),
    10,
  );
  ridge(
    [
      [0, 0.69],
      [0.075, 0.65],
      [0.19, 0.73],
      [0.29, 0.702],
      [0.41, 0.738],
      [0.49, 0.75],
    ],
    choose("#7b9b92", "#304858"),
    7,
    5,
  );
  ridge(
    [
      [0.54, 0.75],
      [0.65, 0.71],
      [0.73, 0.675],
      [0.8, 0.58],
      [0.887, 0.615],
      [1, 0.43],
      [1, 0.755],
    ],
    choose("#66928c", "#2c4450"),
    10,
    5,
  );
  box(
    0,
    horizon,
    w,
    h - horizon,
    gradient(0, horizon, 0, h, [
      [0, choose("#93b6ab", "#385462")],
      [1, choose("#347e7e", "#183746")],
    ]),
  );
  for (let n = 0; n < 1400; n++) {
    let x = rand() * w,
      t = rand(),
      y = horizon + (h - horizon) * t;
    let strength = rand(),
      len = (2 + rand() * 28) * scale;
    box(
      x,
      y,
      len,
      0.4 + rand() * 0.97,
      choose(
        strength > 0.55 ? "#f5dfb656" : "#17566340",
        strength > 0.55 ? "#c1ccd12c" : "#051d2c4a",
      ),
    );
  }
  for (let k = 0; k < 185; k++) {
    const t = rand(),
      length = (rand() * 27 + 3) * scale;
    box(
      sX + (rand() - 0.5) * (45 + rand() * 90) * scale - length / 2,
      horizon + t * h * 0.24,
      length,
      0.6 + rand() * 1.1,
      choose("#ffdf9cb0", "#f6dba579"),
    );
  }
  ridge(
    [
      [0, 0.695],
      [0.059, 0.696],
      [0.125, 0.744],
      [0.236, 0.775],
      [0.263, 0.791],
    ],
    choose("#3a7473", "#243d49"),
    6,
    10,
  );
  ridge(
    [
      [0, 0.82],
      [0.07, 0.842],
      [0.116, 0.895],
      [0.15, 0.906],
      [0.26, 0.98],
      [0.335, 1.01],
    ],
    choose("#174b4a", "#142f39"),
    10,
    16,
  );
  ridge(
    [
      [0, 0.92],
      [0.028, 0.89],
      [0.105, 0.953],
      [0.157, 1.01],
    ],
    choose("#10393c", "#0c232e"),
    10,
    23,
  );
  const towerX = w * (wide ? 0.83 : 0.858),
    towerY = h * (wide ? 0.533 : 0.614);
  const cl = choose("#204b4b", "#102a36"),
    grass = choose("#50735c", "#244442"),
    cliff = choose("#946448", "#4f4647");
  ridge(
    [
      [0.7, 0.942],
      [0.742, 0.885],
      [0.76, 0.835],
      [0.785, 0.813],
      [0.79, 0.67],
      [0.815, towerY / h],
      [0.855, 0.56],
      [0.896, 0.522],
      [0.951, 0.47],
      [1, 0.431],
      [1, 1.02],
    ],
    cl,
    11,
    0,
  );
  const edge = [
    [0.692, 0.935],
    [0.744, 0.906],
    [0.751, 0.861],
    [0.778, 0.817],
    [0.786, 0.643],
    [0.803, towerY / h + 0.02],
    [0.84, towerY / h],
    [0.899, 0.55],
    [0.97, 0.48],
    [1, 0.52],
    [1, 0.64],
    [0.932, 0.61],
    [0.859, 0.697],
    [0.82, 0.75],
    [0.799, 0.891],
  ];
  polygon(
    edge.map(([x, y]) => [x * w, y * h]),
    cliff,
  );
  for (let n = 0; n < 78; n++) {
    let u = rand(),
      x = w * (0.79 + u * 0.146),
      y = h * (towerY / h + (1 - u) * 0.044 + rand() * 0.064);
    let L = (h * 0.914 - y) * rand();
    polygon(
      [
        [x, y],
        [x + w * 0.009, y + 2],
        [x - L * 0.42 + w * 0.009, y + L],
        [x - L * 0.44, y + L],
      ],
      rand() > 0.43
        ? choose("#543f3455", "#081f3188")
        : choose("#eab17a6e", "#786358a0"),
    );
  }
  ridge(
    [
      [0.784, towerY / h + 0.09],
      [0.81, towerY / h - 0.003],
      [0.853, towerY / h - 0.008],
      [0.88, towerY / h + 0.006],
      [0.94, 0.452],
      [1, 0.414],
      [1, towerY / h + 0.085],
    ],
    grass,
    4,
  );
  for (let i = 0; i < 82; i++) {
    const t = rand(),
      x = w * (0.904 + t * 0.106),
      y = h * ((towerY / h + 0.046) * (1 - t) + 0.45 * t);
    pines(
      x,
      y + 2,
      scale * (8 + t * 60) * (0.28 + rand() * 0.76),
      rand() > 0.48 ? cl : choose("#315b51", "#163738"),
    );
  }
  ctx.save();
  ctx.translate(towerX, towerY);
  ctx.scale(scale, scale);
  const stone = choose("#fff5d8", "#eed2a1"),
    shade = choose("#c9b99a", "#957562"),
    roof = choose("#bc4c2a", "#984733"),
    metal = choose("#203d40", "#0a1e26");
  function cottage(x: number, y: number, b: number) {
    box(x, y - 13, b, 14, shade);
    polygon(
      [
        [x, y - 13],
        [x + 6, y - 21],
        [x + 6 + b, y - 21],
        [x + b, y - 13],
      ],
      roof,
    );
    polygon(
      [
        [x, y],
        [x, y - 13],
        [x + 6, y - 21],
        [x + 12, y - 13],
        [x + 12, y],
      ],
      stone,
    );
    box(x + 4, y - 8, 4, 8, metal);
    box(x + 17, y - 9, 3, 4, metal);
    box(x + b - 6, y - 9, 3, 4, metal);
    box(x + b - 7, y - 25, 3, 7, stone);
  }
  cottage(8, 1, 34);
  polygon(
    [
      [-13, 0],
      [-7, -72],
      [7, -72],
      [14, 0],
    ],
    stone,
  );
  polygon(
    [
      [0, 0],
      [3, -72],
      [7, -72],
      [14, 0],
    ],
    shade,
  );
  polygon(
    [
      [-10, -34],
      [-8.7, -51],
      [9.2, -51],
      [11, -34],
    ],
    roof,
  );
  polygon(
    [
      [1.5, -34],
      [2.3, -51],
      [9.2, -51],
      [11, -34],
    ],
    "#5b23224f",
  );
  box(-4, -12, 5, 12, metal);
  box(-2, -29, 3, 6, metal);
  box(-1, -62, 3, 6, metal);
  polygon(
    [
      [-9, -69],
      [-13, -74],
      [13, -74],
      [9, -69],
    ],
    metal,
  );
  box(-13, -76, 26, 2, metal);
  box(-7.5, -89, 15, 13, metal);
  box(-5, -87, 10, 10, choose("#ffcd69", "#ffeda6"));
  box(-0.6, -88, 1.2, 12, metal);
  if (dark)
    polygon(
      [
        [-7, -87],
        [-7, -78],
        [-160, -64],
        [-160, -105],
      ],
      "#ffe6a428",
    );
  polygon(
    [
      [-10, -89],
      [0, -98],
      [10, -89],
    ],
    roof,
  );
  box(-1, -101, 2, 5, metal);
  stroke(
    [
      [-13, -75],
      [-13, -80],
      [13, -80],
      [13, -75],
    ],
    metal,
    1,
  );
  for (let j = -10; j < 13; j += 4) box(j, -80, 0.8, 5, metal);
  ctx.restore();
  ridge(
    [
      [0.654, 1.01],
      [0.706, 0.932],
      [0.767, 0.918],
      [0.846, 0.829],
      [0.873, 0.745],
      [0.918, 0.683],
      [1, 0.61],
      [1, 1.01],
    ],
    choose("#143f41", "#0a202a"),
    13,
    12,
  );
  for (let j = 0; j < 105; j++) {
    const t = rand();
    pines(
      w * (0.87 + t * 0.14),
      h * (0.858 - 0.107 * t),
      (9 + rand() * 39 + t * 61) * scale,
      choose("#173e3a", "#0b2028"),
    );
  }
  for (let j = 0; j < 40; j++) {
    const x = w * (0.69 + rand() * 0.31),
      y = h * (0.998 - rand() * 0.044);
    disk(x, y, rand() * 2.5 * scale, choose("#102f36", "#061d29"));
  }
  function boat(x: number, y: number, s: number) {
    ctx.save();
    ctx.translate(x * w, y * h);
    ctx.scale(s * scale, s * scale);
    polygon(
      [
        [-12, -4],
        [12, -4],
        [6, 0],
        [-7, 0],
      ],
      metal,
    );
    polygon(
      [
        [0, -32],
        [0, -6],
        [-11, -6],
      ],
      stone,
    );
    polygon(
      [
        [2, -25],
        [2, -6],
        [10, -6],
      ],
      choose("#ed8752", "#bc8660"),
    );
    stroke(
      [
        [1, -34],
        [1, -4],
      ],
      metal,
      1,
    );
    box(-7, 3, 18, 0.7, stone);
    ctx.restore();
  }
  boat(0.42, 0.898, 0.86);
  boat(0.535, 0.813, 0.44);
  function bird(x: number, y: number, z: number, a: number) {
    ctx.save();
    ctx.translate(x * w, y * h);
    ctx.rotate(a);
    ctx.scale(scale * z, scale * z);
    ctx.beginPath();
    ctx.moveTo(-12, -4);
    ctx.quadraticCurveTo(-4, -4, 0, 0);
    ctx.quadraticCurveTo(4, -6, 13, -6);
    ctx.quadraticCurveTo(4, -4, 0.6, 3);
    ctx.quadraticCurveTo(-5, -3, -12, -4);
    ink(metal);
    ctx.fill();
    ctx.restore();
  }
  const by = wide ? 0.19 : 0.18,
    bx = wide ? 0 : 0.22;
  bird(0.532 + bx, by, 1, -0.06);
  bird(0.56 + bx, by + 0.075, 0.67, 0.17);
  bird(0.578 + bx, by - 0.062, 0.6, -0.17);
  bird(0.488 + bx, by + 0.065, 0.43, 0.2);
  // A light paper texture ties the layers together.
  {
    const paper = ctx.getImageData(0, 0, canvas.width, canvas.height),
      px = paper.data;
    for (let i = 0; i < px.length; i += 4) {
      const n = (rand() + rand() - 1) * 12;
      px[i] += n;
      px[i + 1] += n;
      px[i + 2] += n;
    }
    ctx.putImageData(paper, 0, 0);
  }
}
