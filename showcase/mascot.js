/* ==========================================================================
   Razzle — Mascot & Editorial Sunday Comic Art Library (window.RazzleArt)
   Style: Garfield-chill Bengal tiger meets lean luxury editorial Sunday comic
   Palette: Anthropic Sand (#ede0cf), Warm Card (#f7efe5), Espresso Ink (#2d1f14),
            Tiger Terracotta (#d97757 / #c46242), Mustard (#ffc857),
            Teal (#2ec4b6), Cobalt (#5b7fff), Crimson (#e63946), Deep Espresso (#1a110a)
   ========================================================================== */
(function (root) {
  'use strict';

  const RazzleArt = {
    /* -----------------------------------------------------------------------
       1. brandMark() — viewBox="0 0 48 48"
       Lean, iconic Razzle Bengal tiger head mark for navbar & favicon.
       Reads sharply at 24px, 32px, 48px, and hero scale on Sand & Espresso.
       ----------------------------------------------------------------------- */
    brandMark: function () {
      return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" fill="none" role="img" aria-label="Razzle Bengal tiger mark" class="rz-art rz-art--brand">
  <defs>
    <clipPath id="rz-bm-head-clip">
      <path d="M 10 17 C 10 9.5, 17 7.5, 24 7.5 C 31 7.5, 38 9.5, 38 17 C 39.2 19.5, 42.5 21.8, 43.2 25.2 C 43.6 27.2, 41.2 28.4, 39.2 28.6 C 40.6 30.2, 40.8 32.4, 38.4 33.8 C 35.6 35.4, 32.8 36.2, 31 38.4 C 29 40.8, 26.8 41.8, 24 41.8 C 21.2 41.8, 19 40.8, 17 38.4 C 15.2 36.2, 12.4 35.4, 9.6 33.8 C 7.2 32.4, 7.4 30.2, 8.8 28.6 C 6.8 28.4, 4.4 27.2, 4.8 25.2 C 5.5 21.8, 8.8 19.5, 10 17 Z"/>
    </clipPath>
    <clipPath id="rz-bm-eye-l">
      <ellipse cx="18.6" cy="23.2" rx="4.2" ry="4.7"/>
    </clipPath>
    <clipPath id="rz-bm-eye-r">
      <ellipse cx="29.4" cy="23.2" rx="4.2" ry="4.7"/>
    </clipPath>
  </defs>

  <!-- Left & Right Ears -->
  <path d="M 13.8 12.8 C 11.4 7.2, 6.8 6.8, 6.2 11.4 C 5.8 14.4, 8.2 17.6, 10.8 18.8 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M 12.2 13.2 C 10.6 9.8, 8.2 9.8, 8.0 12.4 C 7.9 14.0, 9.3 15.6, 10.8 16.2 Z" fill="#f0bda8"/>

  <path d="M 34.2 12.8 C 36.6 7.2, 41.2 6.8, 41.8 11.4 C 42.2 14.4, 39.8 17.6, 37.2 18.8 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M 35.8 13.2 C 37.4 9.8, 39.8 9.8, 40.0 12.4 C 40.1 14.0, 38.7 15.6, 37.2 16.2 Z" fill="#f0bda8"/>

  <!-- Head Base Silhouette -->
  <path d="M 10 17 C 10 9.5, 17 7.5, 24 7.5 C 31 7.5, 38 9.5, 38 17 C 39.2 19.5, 42.5 21.8, 43.2 25.2 C 43.6 27.2, 41.2 28.4, 39.2 28.6 C 40.6 30.2, 40.8 32.4, 38.4 33.8 C 35.6 35.4, 32.8 36.2, 31 38.4 C 29 40.8, 26.8 41.8, 24 41.8 C 21.2 41.8, 19 40.8, 17 38.4 C 15.2 36.2, 12.4 35.4, 9.6 33.8 C 7.2 32.4, 7.4 30.2, 8.8 28.6 C 6.8 28.4, 4.4 27.2, 4.8 25.2 C 5.5 21.8, 8.8 19.5, 10 17 Z" fill="#d97757"/>

  <!-- Clipped Fur Volume, Cream Cheek Ruffs & Bengal Stripes -->
  <g clip-path="url(#rz-bm-head-clip)">
    <!-- Subtle sunlit crown highlight -->
    <path d="M 12 11.5 C 16.5 8.5, 31.5 8.5, 36 11.5 C 32 10.2, 16 10.2, 12 11.5 Z" fill="#ea9879"/>
    <!-- Lower contour warmth -->
    <path d="M 8 33 C 14 39, 34 39, 40 33 L 44 44 L 4 44 Z" fill="#c46242"/>
    <!-- Plush cream lower face & cheek ruffs -->
    <path d="M 4.5 26.5 C 7.5 24.5, 12.8 26.2, 15.8 27.6 C 18.2 25.6, 29.8 25.6, 32.2 27.6 C 35.2 26.2, 40.5 24.5, 43.5 26.5 L 44 43 L 4 43 Z" fill="#f7efe5"/>
    <!-- Soft under-chin shadow -->
    <path d="M 16 37.8 C 19.5 40.6, 28.5 40.6, 32 37.8 C 29 41.8, 19 41.8, 16 37.8 Z" fill="#e5d5c3"/>

    <!-- Forehead Bengal Stripes (organic tapered flames) -->
    <path d="M 24 7.0 C 25.4 10.2, 25.1 13.6, 24 15.8 C 22.9 13.6, 22.6 10.2, 24 7.0 Z" fill="#2d1f14"/>
    <path d="M 17.5 7.8 C 19.3 10.2, 20.5 12.6, 21.1 14.5 C 19.1 13.4, 17.2 11.4, 16.2 8.6 Z" fill="#2d1f14"/>
    <path d="M 30.5 7.8 C 28.7 10.2, 27.5 12.6, 26.9 14.5 C 28.9 13.4, 30.8 11.4, 31.8 8.6 Z" fill="#2d1f14"/>

    <!-- Cheek Stripes -->
    <path d="M 6.2 21.8 C 9.2 22.0, 11.8 23.0, 13.6 24.4 C 11.0 24.6, 8.2 24.2, 5.4 23.6 Z" fill="#2d1f14"/>
    <path d="M 6.0 28.6 C 9.0 28.0, 11.6 28.2, 13.4 29.0 C 11.2 30.0, 8.4 30.4, 5.6 30.2 Z" fill="#2d1f14"/>
    <path d="M 41.8 21.8 C 38.8 22.0, 36.2 23.0, 34.4 24.4 C 37.0 24.6, 39.8 24.2, 42.6 23.6 Z" fill="#2d1f14"/>
    <path d="M 42.0 28.6 C 39.0 28.0, 36.4 28.2, 34.6 29.0 C 36.8 30.0, 39.6 30.4, 42.4 30.2 Z" fill="#2d1f14"/>
  </g>

  <!-- Outer Head Ink Contour -->
  <path d="M 10 17 C 10 9.5, 17 7.5, 24 7.5 C 31 7.5, 38 9.5, 38 17 C 39.2 19.5, 42.5 21.8, 43.2 25.2 C 43.6 27.2, 41.2 28.4, 39.2 28.6 C 40.6 30.2, 40.8 32.4, 38.4 33.8 C 35.6 35.4, 32.8 36.2, 31 38.4 C 29 40.8, 26.8 41.8, 24 41.8 C 21.2 41.8, 19 40.8, 17 38.4 C 15.2 36.2, 12.4 35.4, 9.6 33.8 C 7.2 32.4, 7.4 30.2, 8.8 28.6 C 6.8 28.4, 4.4 27.2, 4.8 25.2 C 5.5 21.8, 8.8 19.5, 10 17 Z" stroke="#2d1f14" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>

  <!-- Garfield Half-Lidded Smug Eyes -->
  <g>
    <!-- Left Eye -->
    <ellipse cx="18.6" cy="23.2" rx="4.2" ry="4.7" fill="#f7efe5"/>
    <g clip-path="url(#rz-bm-eye-l)">
      <ellipse cx="19.5" cy="24.5" rx="1.9" ry="2.2" fill="#1a110a"/>
      <circle cx="20.2" cy="23.6" r="0.7" fill="#f7efe5"/>
      <!-- Heavy half-lid -->
      <path d="M 13 17.5 L 24 17.5 L 24 23.0 C 21.0 22.8, 16.5 22.0, 13 21.2 Z" fill="#d97757"/>
      <path d="M 13.5 21.4 C 16.8 22.2, 20.6 22.8, 23.6 23.0" stroke="#2d1f14" stroke-width="2.1" stroke-linecap="round"/>
    </g>
    <ellipse cx="18.6" cy="23.2" rx="4.2" ry="4.7" stroke="#2d1f14" stroke-width="1.9"/>

    <!-- Right Eye -->
    <ellipse cx="29.4" cy="23.2" rx="4.2" ry="4.7" fill="#f7efe5"/>
    <g clip-path="url(#rz-bm-eye-r)">
      <ellipse cx="30.2" cy="24.5" rx="1.9" ry="2.2" fill="#1a110a"/>
      <circle cx="30.9" cy="23.6" r="0.7" fill="#f7efe5"/>
      <!-- Heavy half-lid, subtly arched for smugness -->
      <path d="M 24 17.5 L 35 17.5 L 35 21.0 C 31.8 22.0, 27.6 22.6, 24 22.8 Z" fill="#d97757"/>
      <path d="M 24.4 22.8 C 27.8 22.5, 31.6 21.8, 34.5 20.9" stroke="#2d1f14" stroke-width="2.1" stroke-linecap="round"/>
    </g>
    <ellipse cx="29.4" cy="23.2" rx="4.2" ry="4.7" stroke="#2d1f14" stroke-width="1.9"/>
  </g>

  <!-- Nose & Confident Smirk -->
  <path d="M 21.0 28.4 C 21.8 27.6, 26.2 27.6, 27.0 28.4 C 27.5 29.0, 25.5 31.4, 24.0 31.4 C 22.5 31.4, 20.5 29.0, 21.0 28.4 Z" fill="#b84a39" stroke="#2d1f14" stroke-width="1.6" stroke-linejoin="round"/>
  <ellipse cx="23.1" cy="28.7" rx="1.1" ry="0.5" fill="#f7efe5" opacity="0.85"/>

  <!-- Plush Muzzle Curve & Asymmetric Garfield Smirk -->
  <path d="M 24 31.4 C 24 33.4, 21.8 34.8, 19.2 34.0" stroke="#2d1f14" stroke-width="1.8" stroke-linecap="round"/>
  <path d="M 24 31.4 C 24.6 34.2, 27.8 35.2, 30.8 33.2" stroke="#2d1f14" stroke-width="1.8" stroke-linecap="round"/>
  <path d="M 30.2 32.3 C 31.2 32.7, 31.4 33.7, 30.7 34.2" stroke="#2d1f14" stroke-width="1.4" stroke-linecap="round"/>
  <path d="M 21.8 37.3 C 23.2 38.0, 25.2 38.0, 26.4 37.2" stroke="#2d1f14" stroke-width="1.3" stroke-linecap="round" opacity="0.65"/>

  <!-- Crisp Whiskers -->
  <path d="M 13.5 31.2 C 9.8 30.6, 6.2 30.8, 3.2 31.6" stroke="#2d1f14" stroke-width="1.4" stroke-linecap="round"/>
  <path d="M 13.8 33.4 C 10.2 33.8, 7.0 34.6, 4.4 36.0" stroke="#2d1f14" stroke-width="1.4" stroke-linecap="round"/>
  <path d="M 34.5 31.2 C 38.2 30.6, 41.8 30.8, 44.8 31.6" stroke="#2d1f14" stroke-width="1.4" stroke-linecap="round"/>
  <path d="M 34.2 33.4 C 37.8 33.8, 41.0 34.6, 43.6 36.0" stroke="#2d1f14" stroke-width="1.4" stroke-linecap="round"/>
</svg>`;
    },

    /* -----------------------------------------------------------------------
       2. heroTiger() — viewBox="0 0 460 360"
       The centerpiece! Chill Razzle lounging sideways/reclined (classic Garfield
       sofa-king posture) on a minimal terracotta/sand ground line, half-lidded
       smug eyes, head propped lazily on right paw, left paw propping up a
       vintage stitched leather football, steaming espresso mug nearby, curled
       expressive striped tail swaying slowly.
       ----------------------------------------------------------------------- */
    heroTiger: function () {
      return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 460 360" fill="none" role="img" aria-label="Razzle lounging with a football and steaming espresso" class="rz-art rz-art--hero">
  <defs>
    <clipPath id="rz-hero-body-clip">
      <path d="M 150 202 C 175 186, 224 182, 266 196 C 306 208, 344 224, 356 258 C 364 282, 348 308, 314 312 C 266 318, 198 318, 152 308 C 122 302, 114 278, 124 248 C 130 226, 138 210, 150 202 Z"/>
    </clipPath>
    <clipPath id="rz-hero-head-clip">
      <path d="M 114 118 C 115 84, 144 74, 174 75 C 204 76, 232 88, 231 122 C 236 132, 249 140, 250 154 C 251 163, 241 168, 233 169 C 239 176, 238 186, 227 191 C 214 197, 202 200, 194 208 C 185 216, 174 220, 162 219 C 150 218, 140 213, 132 204 C 124 196, 111 193, 102 186 C 93 179, 94 170, 101 164 C 92 162, 85 155, 88 145 C 91 134, 107 127, 114 118 Z"/>
    </clipPath>
    <clipPath id="rz-hero-tail-clip">
      <path d="M 336 276 C 368 278, 404 268, 420 238 C 436 208, 428 164, 404 148 C 388 138, 370 144, 370 158 C 370 172, 386 174, 392 168 C 397 163, 405 168, 405 184 C 405 212, 386 244, 340 250 Z"/>
    </clipPath>
    <clipPath id="rz-hero-ball-clip">
      <ellipse cx="304" cy="196" rx="44" ry="28" transform="rotate(-12 304 196)"/>
    </clipPath>
    <clipPath id="rz-hero-eye-l">
      <ellipse cx="149" cy="144" rx="16.5" ry="18.5"/>
    </clipPath>
    <clipPath id="rz-hero-eye-r">
      <ellipse cx="192" cy="145" rx="16.5" ry="18.5"/>
    </clipPath>
  </defs>

  <!-- Minimal Editorial Ground Shadow & Baseline -->
  <ellipse cx="218" cy="316" rx="176" ry="11" fill="#b86b4b" opacity="0.24"/>
  <path d="M 28 317 L 424 317" stroke="#c46242" stroke-width="2" stroke-linecap="round" opacity="0.5"/>
  <path d="M 64 323 L 108 323 M 332 323 L 368 323" stroke="#d97757" stroke-width="1.5" stroke-linecap="round" opacity="0.4"/>

  <!-- Swaying Expressive Striped Tail (anchored at hip root) -->
  <g class="rz-tail" style="transform-box: fill-box; transform-origin: 10% 85%;">
    <path d="M 336 276 C 368 278, 404 268, 420 238 C 436 208, 428 164, 404 148 C 388 138, 370 144, 370 158 C 370 172, 386 174, 392 168 C 397 163, 405 168, 405 184 C 405 212, 386 244, 340 250 Z" fill="#d97757"/>
    <g clip-path="url(#rz-hero-tail-clip)">
      <!-- Tail underside shading -->
      <path d="M 340 264 C 374 266, 408 250, 422 216 L 442 248 L 352 292 Z" fill="#c46242"/>
      <!-- Organic wrap-around tail stripes -->
      <path d="M 366 244 C 374 256, 378 268, 374 282 L 386 280 C 388 264, 382 250, 374 240 Z" fill="#2d1f14"/>
      <path d="M 392 224 C 406 232, 418 242, 422 252 L 430 238 C 422 228, 410 220, 398 214 Z" fill="#2d1f14"/>
      <path d="M 402 192 C 416 192, 428 196, 434 202 L 435 188 C 426 183, 414 182, 402 183 Z" fill="#2d1f14"/>
      <path d="M 396 164 C 408 158, 418 154, 424 156 L 418 144 C 408 146, 398 152, 392 158 Z" fill="#2d1f14"/>
      <!-- Dark expressive tail tip -->
      <path d="M 366 138 C 380 136, 394 142, 396 154 C 392 172, 372 178, 366 162 Z" fill="#2d1f14"/>
    </g>
    <path d="M 336 276 C 368 278, 404 268, 420 238 C 436 208, 428 164, 404 148 C 388 138, 370 144, 370 158 C 370 172, 386 174, 392 168 C 397 163, 405 168, 405 184 C 405 212, 386 244, 340 250" stroke="#2d1f14" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
  </g>

  <!-- Back Hind Leg (tucked behind front hind leg) -->
  <g>
    <path d="M 326 280 C 350 278, 382 284, 392 298 C 398 308, 388 317, 368 317 C 348 317, 330 310, 318 304 Z" fill="#c46242" stroke="#2d1f14" stroke-width="3.1" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M 378 301 C 383 305, 384 311, 380 315 M 367 303 C 371 307, 371 312, 368 316" stroke="#2d1f14" stroke-width="2.1" stroke-linecap="round"/>
  </g>

  <!-- Reclining Feline Torso & Plush Belly -->
  <g>
    <path d="M 150 202 C 175 186, 224 182, 266 196 C 306 208, 344 224, 356 258 C 364 282, 348 308, 314 312 C 266 318, 198 318, 152 308 C 122 302, 114 278, 124 248 C 130 226, 138 210, 150 202 Z" fill="#d97757"/>
    <g clip-path="url(#rz-hero-body-clip)">
      <!-- Warm sunlit top-back rim -->
      <path d="M 168 188 C 216 184, 280 198, 332 224 C 282 208, 214 198, 168 198 Z" fill="#ea9879"/>
      <!-- Plush Cream Belly Sweep -->
      <path d="M 136 226 C 178 224, 232 234, 276 254 C 304 268, 318 294, 312 316 L 128 316 Z" fill="#f7efe5"/>
      <!-- Soft sand belly contour shadow -->
      <path d="M 134 292 C 188 302, 256 302, 316 290 L 320 320 L 128 320 Z" fill="#e5d5c3"/>
      <!-- Rich Haunch Shadow -->
      <path d="M 294 284 C 322 280, 344 266, 358 248 L 368 318 L 288 318 Z" fill="#c46242"/>
      <!-- Curved Bengal Back & Rib Stripes -->
      <path d="M 206 184 C 214 202, 216 220, 211 236 C 202 222, 198 204, 194 184 Z" fill="#2d1f14"/>
      <path d="M 244 188 C 250 208, 250 228, 242 244 C 234 228, 232 208, 232 186 Z" fill="#2d1f14"/>
      <path d="M 284 198 C 286 220, 282 240, 272 254 C 266 236, 268 216, 272 194 Z" fill="#2d1f14"/>
      <path d="M 322 214 C 320 234, 312 250, 300 262 C 298 244, 304 226, 311 208 Z" fill="#2d1f14"/>
      <path d="M 348 238 C 342 254, 332 266, 318 274 C 322 258, 332 246, 342 232 Z" fill="#2d1f14"/>
    </g>
    <path d="M 150 202 C 175 186, 224 182, 266 196 C 306 208, 344 224, 356 258 C 364 282, 348 308, 314 312 C 266 318, 198 318, 152 308 C 122 302, 114 278, 124 248 C 130 226, 138 210, 150 202 Z" stroke="#2d1f14" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
  </g>

  <!-- Front Crossed Chill Hind Leg & Plush Paw -->
  <g>
    <path d="M 274 260 C 296 248, 336 254, 348 278 C 356 294, 368 292, 376 300 C 382 308, 374 318, 352 318 C 326 318, 306 310, 282 304 C 266 300, 258 274, 274 260 Z" fill="#d97757" stroke="#2d1f14" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
    <!-- Cream paw tip & toe creases -->
    <path d="M 342 296 C 356 294, 372 296, 376 304 C 378 311, 368 316, 352 316 C 342 316, 336 310, 338 302 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.4" stroke-linejoin="round"/>
    <path d="M 357 302 C 361 307, 361 312, 358 316 M 367 301 C 370 306, 370 311, 367 315" stroke="#2d1f14" stroke-width="2.1" stroke-linecap="round"/>
    <!-- Leg stripes -->
    <path d="M 294 256 C 298 268, 296 278, 290 286 C 284 276, 284 264, 286 256 Z" fill="#2d1f14"/>
    <path d="M 318 258 C 320 270, 316 280, 310 288 C 306 276, 308 266, 310 256 Z" fill="#2d1f14"/>
  </g>

  <!-- Vintage Stitched Leather Football (propped naturally beside ribs/hip) -->
  <g class="rz-float" style="transform-box: fill-box; transform-origin: 50% 50%;">
    <ellipse cx="304" cy="196" rx="44" ry="28" transform="rotate(-12 304 196)" fill="#9e472a"/>
    <g clip-path="url(#rz-hero-ball-clip)">
      <!-- Leather panel highlight & underside shadow -->
      <path d="M 254 184 C 286 164, 324 162, 354 176 C 324 178, 286 184, 254 194 Z" fill="#bc5c3c"/>
      <path d="M 256 214 C 288 224, 328 216, 354 198 L 358 234 L 254 234 Z" fill="#73301b"/>
      <!-- Vintage Cream End Stripes -->
      <path d="M 273 171 C 277 190, 283 208, 289 224" stroke="#f7efe5" stroke-width="5.5" stroke-linecap="round"/>
      <path d="M 325 161 C 329 180, 335 198, 341 214" stroke="#f7efe5" stroke-width="5.5" stroke-linecap="round"/>
      <!-- Mid-seam line -->
      <path d="M 258 206 C 290 196, 322 188, 352 184" stroke="#2d1f14" stroke-width="1.6" opacity="0.45"/>
    </g>
    <ellipse cx="304" cy="196" rx="44" ry="28" transform="rotate(-12 304 196)" stroke="#2d1f14" stroke-width="3.0"/>
    <!-- Stitched Cream Laces -->
    <path d="M 288 186 L 319 180" stroke="#2d1f14" stroke-width="4.2" stroke-linecap="round"/>
    <path d="M 288 186 L 319 180" stroke="#f7efe5" stroke-width="2.2" stroke-linecap="round"/>
    <path d="M 293 180 L 296 190 M 300 179 L 303 189 M 307 177 L 310 187 M 314 176 L 317 186" stroke="#2d1f14" stroke-width="3.6" stroke-linecap="round"/>
    <path d="M 293 180 L 296 190 M 300 179 L 303 189 M 307 177 L 310 187 M 314 176 L 317 186" stroke="#f7efe5" stroke-width="1.8" stroke-linecap="round"/>
  </g>

  <!-- Left Arm & Lazy Paw Draped Smoothly Over Crest of Football -->
  <g>
    <path d="M 206 218 C 224 210, 240 196, 254 180 C 266 166, 280 162, 292 166 C 298 168, 296 180, 286 184 C 274 188, 266 196, 256 214 C 246 230, 228 242, 210 244" fill="#d97757" stroke="#2d1f14" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
    <!-- Forearm stripes -->
    <path d="M 238 200 C 246 204, 251 210, 253 216 C 244 214, 238 210, 234 204 Z" fill="#2d1f14"/>
    <path d="M 252 183 C 259 187, 264 191, 266 197 C 258 195, 252 191, 248 187 Z" fill="#2d1f14"/>
    <!-- Cream lazy paw curved naturally over football crest -->
    <path d="M 272 164 C 284 159, 304 162, 309 171 C 312 178, 302 184, 288 183 C 276 182, 266 174, 272 164 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.6" stroke-linejoin="round"/>
    <path d="M 293 169 C 296 174, 295 179, 291 182 M 302 169 C 304 174, 304 178, 300 181" stroke="#2d1f14" stroke-width="2.0" stroke-linecap="round"/>
  </g>

  <!-- Jaunty Mustard Neckerchief (Chief of Staff Signature) -->
  <g>
    <path d="M 136 198 C 156 218, 194 218, 212 200 C 216 212, 212 224, 198 232 C 180 242, 152 240, 136 222 Z" fill="#ffc857" stroke="#2d1f14" stroke-width="2.8" stroke-linejoin="round"/>
    <!-- Scarf drape fold & knot -->
    <path d="M 164 232 C 156 248, 160 264, 174 268 C 186 260, 190 246, 184 232 Z" fill="#ffc857" stroke="#2d1f14" stroke-width="2.6" stroke-linejoin="round"/>
    <path d="M 166 232 C 172 244, 174 256, 174 264" stroke="#d97757" stroke-width="2.4" stroke-linecap="round"/>
    <ellipse cx="174" cy="230" rx="10" ry="7.5" fill="#ffc857" stroke="#2d1f14" stroke-width="2.6"/>
    <path d="M 168 228 C 172 226, 176 226, 180 228" stroke="#c46242" stroke-width="1.6" stroke-linecap="round"/>
  </g>

  <!-- Right Arm Propping Head (Unified Seamless Lounge Elbow on Ground) -->
  <g>
    <path d="M 140 218 C 138 242, 138 272, 144 294 C 146 306, 134 316, 118 315 C 102 314, 94 304, 96 286 C 98 256, 98 220, 106 194 C 110 184, 128 184, 132 198 C 134 212, 132 238, 132 264" fill="#d97757" stroke="#2d1f14" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
    <!-- Subtle inner elbow fold tick -->
    <path d="M 129 272 C 126 278, 120 282, 114 282" stroke="#2d1f14" stroke-width="2.2" stroke-linecap="round"/>
    <!-- Warm contour shade along elbow base -->
    <path d="M 99 294 C 104 308, 128 311, 140 301" stroke="#c46242" stroke-width="3.5" stroke-linecap="round" opacity="0.65"/>
    <!-- Arm stripes -->
    <path d="M 98 250 C 107 248, 115 250, 121 254 C 113 258, 105 258, 97 256 Z" fill="#2d1f14"/>
    <path d="M 101 226 C 110 224, 118 226, 124 230 C 116 234, 108 234, 100 232 Z" fill="#2d1f14"/>
    <!-- Right Paw tucked lazily under cheek -->
    <path d="M 102 194 C 102 180, 118 174, 130 180 C 138 184, 138 198, 128 204 C 116 210, 102 204, 102 194 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.6" stroke-linejoin="round"/>
    <path d="M 114 182 C 115 189, 114 195, 112 199 M 123 182 C 124 188, 124 194, 122 198" stroke="#2d1f14" stroke-width="2.0" stroke-linecap="round"/>
  </g>

  <!-- Razzle's Iconic Head (Slight Chill Tilt, Garfield Half-Lidded Swagger) -->
  <g transform="rotate(-5 170 150)">
    <!-- Left & Right Ears -->
    <path d="M 134 94 C 122 64, 96 64, 94 88 C 92 104, 104 120, 118 124 Z" fill="#d97757" stroke="#2d1f14" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M 126 96 C 118 78, 104 78, 103 92 C 103 102, 110 110, 118 113 Z" fill="#f0bda8"/>
    <path d="M 112 106 C 116 102, 120 100, 124 100" stroke="#f7efe5" stroke-width="2.4" stroke-linecap="round"/>

    <path d="M 212 96 C 226 66, 250 68, 252 92 C 253 108, 241 122, 228 126 Z" fill="#d97757" stroke="#2d1f14" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M 220 98 C 228 80, 241 82, 242 96 C 242 105, 236 112, 228 115 Z" fill="#f0bda8"/>
    <path d="M 234 108 C 230 104, 226 102, 222 102" stroke="#f7efe5" stroke-width="2.4" stroke-linecap="round"/>

    <!-- Head Base -->
    <path d="M 114 118 C 115 84, 144 74, 174 75 C 204 76, 232 88, 231 122 C 236 132, 249 140, 250 154 C 251 163, 241 168, 233 169 C 239 176, 238 186, 227 191 C 214 197, 202 200, 194 208 C 185 216, 174 220, 162 219 C 150 218, 140 213, 132 204 C 124 196, 111 193, 102 186 C 93 179, 94 170, 101 164 C 92 162, 85 155, 88 145 C 91 134, 107 127, 114 118 Z" fill="#d97757"/>

    <g clip-path="url(#rz-hero-head-clip)">
      <!-- Sunlit brow highlight -->
      <path d="M 124 88 C 150 78, 196 78, 222 90 C 198 85, 148 84, 124 88 Z" fill="#ea9879"/>
      <!-- Cream cheek ruffs & plush lower muzzle -->
      <path d="M 86 154 C 102 146, 124 154, 138 162 C 150 154, 194 154, 206 164 C 222 156, 240 150, 254 158 L 256 226 L 84 226 Z" fill="#f7efe5"/>
      <!-- Subtle warm muzzle shadow -->
      <path d="M 134 200 C 154 214, 186 214, 204 198 L 208 224 L 130 224 Z" fill="#e5d5c3"/>

      <!-- Expressive Forehead Stripes -->
      <path d="M 173 72 C 179 86, 178 100, 172 110 C 167 100, 167 86, 173 72 Z" fill="#2d1f14"/>
      <path d="M 146 76 C 154 88, 159 98, 161 106 C 152 101, 144 92, 139 80 Z" fill="#2d1f14"/>
      <path d="M 200 78 C 192 90, 187 99, 184 107 C 193 102, 201 94, 207 82 Z" fill="#2d1f14"/>

      <!-- Cheek Stripes (sweeping inward) -->
      <path d="M 94 134 C 110 135, 122 140, 130 146 C 118 147, 104 146, 90 142 Z" fill="#2d1f14"/>
      <path d="M 90 162 C 106 159, 118 161, 127 165 C 116 170, 102 171, 88 170 Z" fill="#2d1f14"/>
      <path d="M 246 138 C 230 138, 218 142, 210 148 C 222 150, 236 149, 250 146 Z" fill="#2d1f14"/>
      <path d="M 246 166 C 230 162, 218 164, 210 168 C 221 173, 234 175, 248 174 Z" fill="#2d1f14"/>
    </g>

    <!-- Head Outer Contour -->
    <path d="M 114 118 C 115 84, 144 74, 174 75 C 204 76, 232 88, 231 122 C 236 132, 249 140, 250 154 C 251 163, 241 168, 233 169 C 239 176, 238 186, 227 191 C 214 197, 202 200, 194 208 C 185 216, 174 220, 162 219 C 150 218, 140 213, 132 204 C 124 196, 111 193, 102 186 C 93 179, 94 170, 101 164 C 92 162, 85 155, 88 145 C 91 134, 107 127, 114 118 Z" stroke="#2d1f14" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>

    <!-- Expressive Garfield Eyes (Blink Group) -->
    <g class="rz-blink" style="transform-box: fill-box; transform-origin: 50% 50%;">
      <!-- Left Eye -->
      <ellipse cx="149" cy="144" rx="16.5" ry="18.5" fill="#f7efe5"/>
      <g clip-path="url(#rz-hero-eye-l)">
        <ellipse cx="153" cy="149" rx="6.8" ry="8.0" fill="#1a110a"/>
        <circle cx="155.8" cy="145.6" r="2.4" fill="#f7efe5"/>
        <!-- Heavy Terracotta Eyelid -->
        <path d="M 128 122 L 170 122 L 170 144.5 C 156 143.5, 140 140.5, 128 137.5 Z" fill="#d97757"/>
        <path d="M 131 135 C 145 137, 157 139, 168 140" stroke="#c46242" stroke-width="2.2" stroke-linecap="round"/>
        <path d="M 130 138.2 C 143 141.2, 156 143.5, 168 144.4" stroke="#2d1f14" stroke-width="3.4" stroke-linecap="round"/>
      </g>
      <ellipse cx="149" cy="144" rx="16.5" ry="18.5" stroke="#2d1f14" stroke-width="2.8"/>

      <!-- Right Eye -->
      <ellipse cx="192" cy="145" rx="16.5" ry="18.5" fill="#f7efe5"/>
      <g clip-path="url(#rz-hero-eye-r)">
        <ellipse cx="195" cy="150" rx="6.8" ry="8.0" fill="#1a110a"/>
        <circle cx="197.8" cy="146.6" r="2.4" fill="#f7efe5"/>
        <!-- Heavy Terracotta Eyelid (subtly arched for smug wit) -->
        <path d="M 172 122 L 214 122 L 214 137.0 C 201 141.0, 187 143.5, 172 144.5 Z" fill="#d97757"/>
        <path d="M 174 140 C 186 139, 198 137, 211 134" stroke="#c46242" stroke-width="2.2" stroke-linecap="round"/>
        <path d="M 174 144.4 C 187 143.5, 200 140.8, 212 137.2" stroke="#2d1f14" stroke-width="3.4" stroke-linecap="round"/>
      </g>
      <ellipse cx="192" cy="145" rx="16.5" ry="18.5" stroke="#2d1f14" stroke-width="2.8"/>
    </g>

    <!-- Subtle Arching Smug Eyebrow Accent -->
    <path d="M 183 118 C 193 113, 204 114, 211 119" stroke="#2d1f14" stroke-width="2.4" stroke-linecap="round"/>
    <path d="M 134 121 C 143 119, 152 120, 158 123" stroke="#2d1f14" stroke-width="2.2" stroke-linecap="round"/>

    <!-- Plush Muzzle, Dusky Rose Nose & Unbothered Garfield Smirk -->
    <path d="M 159 167 C 163 162.5, 179 162.5, 183 167 C 185 170, 177 179, 171 179 C 165 179, 157 170, 159 167 Z" fill="#b84a39" stroke="#2d1f14" stroke-width="2.4" stroke-linejoin="round"/>
    <ellipse cx="167.5" cy="167.8" rx="3.8" ry="1.8" fill="#f7efe5" opacity="0.82"/>

    <!-- Smirk mouth line -->
    <path d="M 171 179 C 170 187, 160 192, 150 188" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round"/>
    <path d="M 171 179 C 173 190, 188 195, 201 185" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round"/>
    <path d="M 198.5 181.5 C 202.5 183.0, 203.2 187.2, 200.2 189.2" stroke="#2d1f14" stroke-width="2.0" stroke-linecap="round"/>
    <!-- Subtle chin puff -->
    <path d="M 162 201 C 168 205, 176 205, 182 201" stroke="#2d1f14" stroke-width="1.8" stroke-linecap="round" opacity="0.6"/>

    <!-- Whisker Freckle Dots -->
    <circle cx="145" cy="176" r="1.5" fill="#2d1f14"/>
    <circle cx="139" cy="181" r="1.5" fill="#2d1f14"/>
    <circle cx="147" cy="183" r="1.4" fill="#2d1f14"/>
    <circle cx="196" cy="176" r="1.5" fill="#2d1f14"/>
    <circle cx="202" cy="181" r="1.5" fill="#2d1f14"/>
    <circle cx="194" cy="183" r="1.4" fill="#2d1f14"/>

    <!-- Sweeping Tapered Whiskers (Dual-surface warm espresso) -->
    <path d="M 134 176 C 110 173, 92 175, 72 181" stroke="#664532" stroke-width="2.1" stroke-linecap="round"/>
    <path d="M 135 184 C 112 186, 94 191, 78 200" stroke="#664532" stroke-width="2.0" stroke-linecap="round"/>
    <path d="M 207 177 C 230 175, 248 177, 266 184" stroke="#664532" stroke-width="2.1" stroke-linecap="round"/>
    <path d="M 206 185 C 228 188, 244 194, 258 203" stroke="#664532" stroke-width="2.0" stroke-linecap="round"/>
  </g>

  <!-- Steaming Mid-Century Espresso Mug (Left Foreground) -->
  <g>
    <!-- Rising Espresso Steam Wisps (Dual-surface warm tone) -->
    <path class="rz-steam" d="M 52 246 C 46 234, 58 224, 52 212 C 48 204, 54 198, 56 194" stroke="#d97757" stroke-width="2.4" stroke-linecap="round" opacity="0.72"/>
    <path class="rz-steam" style="animation-delay: -1.1s;" d="M 64 242 C 70 229, 58 219, 65 205 C 69 197, 63 190, 62 186" stroke="#c48d75" stroke-width="2.2" stroke-linecap="round" opacity="0.65"/>
    <path class="rz-steam" style="animation-delay: -2.2s;" d="M 75 247 C 79 238, 72 230, 77 220" stroke="#ffc857" stroke-width="2.0" stroke-linecap="round" opacity="0.6"/>

    <!-- Mug Handle -->
    <path d="M 41 268 C 28 268, 26 292, 41 294" stroke="#2d1f14" stroke-width="6.5" stroke-linecap="round"/>
    <path d="M 41 268 C 28 268, 26 292, 41 294" stroke="#f7efe5" stroke-width="2.4" stroke-linecap="round"/>

    <!-- Mug Body -->
    <path d="M 41 258 L 83 258 L 80 303 C 79.5 310, 72 314, 62 314 C 52 314, 44.5 310, 44 303 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.8" stroke-linejoin="round"/>
    <!-- Mustard Editorial Band -->
    <path d="M 42.6 279 L 81.4 279 L 80.5 294 L 43.5 294 Z" fill="#ffc857"/>
    <path d="M 42.6 279 L 81.4 279 M 43.5 294 L 80.5 294" stroke="#2d1f14" stroke-width="1.8"/>
    <!-- Terracotta Stripe Detail -->
    <path d="M 55 286.5 L 69 286.5" stroke="#d97757" stroke-width="3.0" stroke-linecap="round"/>
    <!-- Mug Rim & Rich Espresso Crema -->
    <ellipse cx="62" cy="258" rx="21" ry="6.2" fill="#2d1f14" stroke="#2d1f14" stroke-width="2.6"/>
    <ellipse cx="62" cy="258.6" rx="16.5" ry="3.8" fill="#5c3824"/>
    <path d="M 52 257.5 C 58 256.2, 66 256.2, 72 257.5" stroke="#c48d75" stroke-width="1.5" stroke-linecap="round" opacity="0.8"/>
  </g>
</svg>`;
    },

    /* -----------------------------------------------------------------------
       3. peekingTiger() — viewBox="0 0 260 150"
       Razzle peeking lazily over the top edge of a card — two striped paws
       hooked cleanly over the bottom baseline (y=148), half-lidded eyes
       glancing DOWN at the stats with one eyebrow subtly arched & a smirk.
       ----------------------------------------------------------------------- */
    peekingTiger: function () {
      return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 150" fill="none" role="img" aria-label="Razzle peeking over the card edge" class="rz-art rz-art--peek">
  <defs>
    <clipPath id="rz-peek-stage">
      <rect x="0" y="0" width="260" height="148"/>
    </clipPath>
    <clipPath id="rz-peek-head-clip">
      <path d="M 76 70 C 78 36, 102 26, 130 26 C 158 26, 182 36, 184 70 C 190 79, 200 88, 201 100 C 201 108, 193 113, 186 114 C 190 122, 188 131, 178 136 C 166 142, 152 146, 130 146 C 108 146, 94 142, 82 136 C 72 131, 70 122, 74 114 C 67 113, 59 108, 59 100 C 60 88, 70 79, 76 70 Z"/>
    </clipPath>
    <clipPath id="rz-peek-eye-l">
      <ellipse cx="109" cy="87" rx="15" ry="17"/>
    </clipPath>
    <clipPath id="rz-peek-eye-r">
      <ellipse cx="151" cy="87" rx="15" ry="17"/>
    </clipPath>
  </defs>

  <g clip-path="url(#rz-peek-stage)">
    <!-- Subtle Head & Neck Rising Behind Baseline -->
    <g transform="rotate(2.5 130 112)">
      <!-- Left & Right Ears -->
      <path d="M 94 42 C 84 16, 62 16, 60 36 C 58 50, 68 64, 80 68 Z" fill="#d97757" stroke="#2d1f14" stroke-width="3.0" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 87 44 C 80 28, 69 29, 68 41 C 68 49, 74 56, 81 59 Z" fill="#f0bda8"/>

      <path d="M 166 42 C 176 16, 198 16, 200 36 C 202 50, 192 64, 180 68 Z" fill="#d97757" stroke="#2d1f14" stroke-width="3.0" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 173 44 C 180 28, 191 29, 192 41 C 192 49, 186 56, 179 59 Z" fill="#f0bda8"/>

      <!-- Neck/Bandana Suggestion Below Chin -->
      <path d="M 96 132 L 164 132 L 168 152 L 92 152 Z" fill="#ffc857" stroke="#2d1f14" stroke-width="2.8"/>

      <!-- Head Base -->
      <path d="M 76 70 C 78 36, 102 26, 130 26 C 158 26, 182 36, 184 70 C 190 79, 200 88, 201 100 C 201 108, 193 113, 186 114 C 190 122, 188 131, 178 136 C 166 142, 152 146, 130 146 C 108 146, 94 142, 82 136 C 72 131, 70 122, 74 114 C 67 113, 59 108, 59 100 C 60 88, 70 79, 76 70 Z" fill="#d97757"/>

      <g clip-path="url(#rz-peek-head-clip)">
        <!-- Crown highlight -->
        <path d="M 86 38 C 110 29, 150 29, 174 38 C 152 34, 108 34, 86 38 Z" fill="#ea9879"/>
        <!-- Cream Cheek Ruffs & Muzzle -->
        <path d="M 56 102 C 70 94, 88 100, 100 107 C 112 98, 148 98, 160 107 C 172 100, 190 94, 204 102 L 206 154 L 54 154 Z" fill="#f7efe5"/>
        <path d="M 98 134 C 114 144, 146 144, 162 134 L 166 154 L 94 154 Z" fill="#e5d5c3"/>

        <!-- Forehead Bengal Stripes -->
        <path d="M 130 23 C 135 36, 134 49, 130 58 C 126 49, 125 36, 130 23 Z" fill="#2d1f14"/>
        <path d="M 105 27 C 112 38, 117 48, 119 55 C 111 50, 104 42, 99 31 Z" fill="#2d1f14"/>
        <path d="M 155 27 C 148 38, 143 48, 141 55 C 149 50, 156 42, 161 31 Z" fill="#2d1f14"/>

        <!-- Cheek Stripes -->
        <path d="M 62 84 C 76 85, 86 89, 93 94 C 82 95, 70 94, 58 91 Z" fill="#2d1f14"/>
        <path d="M 60 109 C 74 106, 84 108, 92 112 C 82 116, 70 118, 58 117 Z" fill="#2d1f14"/>
        <path d="M 198 84 C 184 85, 174 89, 167 94 C 178 95, 190 94, 202 91 Z" fill="#2d1f14"/>
        <path d="M 200 109 C 186 106, 176 108, 168 112 C 178 116, 190 118, 202 117 Z" fill="#2d1f14"/>
      </g>

      <!-- Head Outline -->
      <path d="M 76 70 C 78 36, 102 26, 130 26 C 158 26, 182 36, 184 70 C 190 79, 200 88, 201 100 C 201 108, 193 113, 186 114 C 190 122, 188 131, 178 136 C 166 142, 152 146, 130 146 C 108 146, 94 142, 82 136 C 72 131, 70 122, 74 114 C 67 113, 59 108, 59 100 C 60 88, 70 79, 76 70 Z" stroke="#2d1f14" stroke-width="3.0" stroke-linecap="round" stroke-linejoin="round"/>

      <!-- Half-Lidded Eyes Glancing DOWN at the Card Stats -->
      <g class="rz-blink" style="transform-box: fill-box; transform-origin: 50% 50%;">
        <!-- Left Eye -->
        <ellipse cx="109" cy="87" rx="15" ry="17" fill="#f7efe5"/>
        <g clip-path="url(#rz-peek-eye-l)">
          <ellipse cx="110" cy="96.5" rx="6.2" ry="6.8" fill="#1a110a"/>
          <circle cx="112.5" cy="93.5" r="2.1" fill="#f7efe5"/>
          <path d="M 90 66 L 128 66 L 128 87.5 C 116 86.5, 102 85.0, 90 83.0 Z" fill="#d97757"/>
          <path d="M 92 83.2 C 103 85.2, 115 86.5, 126 87.5" stroke="#2d1f14" stroke-width="3.2" stroke-linecap="round"/>
        </g>
        <ellipse cx="109" cy="87" rx="15" ry="17" stroke="#2d1f14" stroke-width="2.6"/>

        <!-- Right Eye -->
        <ellipse cx="151" cy="87" rx="15" ry="17" fill="#f7efe5"/>
        <g clip-path="url(#rz-peek-eye-r)">
          <ellipse cx="150" cy="96.5" rx="6.2" ry="6.8" fill="#1a110a"/>
          <circle cx="152.5" cy="93.5" r="2.1" fill="#f7efe5"/>
          <path d="M 132 66 L 170 66 L 170 81.5 C 158 84.5, 146 86.2, 132 87.0 Z" fill="#d97757"/>
          <path d="M 134 87.0 C 146 86.0, 158 84.2, 168 81.5" stroke="#2d1f14" stroke-width="3.2" stroke-linecap="round"/>
        </g>
        <ellipse cx="151" cy="87" rx="15" ry="17" stroke="#2d1f14" stroke-width="2.6"/>
      </g>

      <!-- Raised Right Eyebrow ("I already ran the numbers") -->
      <path d="M 142 63 C 151 57, 162 58, 169 64" stroke="#2d1f14" stroke-width="2.4" stroke-linecap="round"/>
      <path d="M 95 66 C 103 64, 112 65, 118 68" stroke="#2d1f14" stroke-width="2.1" stroke-linecap="round"/>

      <!-- Nose & Subtle Smirk -->
      <path d="M 119 109 C 122 105.5, 138 105.5, 141 109 C 142.5 111.5, 135 119, 130 119 C 125 119, 117.5 111.5, 119 109 Z" fill="#b84a39" stroke="#2d1f14" stroke-width="2.2" stroke-linejoin="round"/>
      <ellipse cx="127" cy="109.6" rx="3.2" ry="1.5" fill="#f7efe5" opacity="0.82"/>
      <path d="M 130 119 C 129 126, 120 130, 112 126.5" stroke="#2d1f14" stroke-width="2.4" stroke-linecap="round"/>
      <path d="M 130 119 C 132 128, 145 132, 156 123.5" stroke="#2d1f14" stroke-width="2.4" stroke-linecap="round"/>
      <path d="M 154 120.5 C 157.5 122, 158 125.5, 155.5 127" stroke="#2d1f14" stroke-width="1.8" stroke-linecap="round"/>

      <!-- Whisker Dots & Whiskers -->
      <circle cx="106" cy="117" r="1.4" fill="#2d1f14"/>
      <circle cx="101" cy="122" r="1.3" fill="#2d1f14"/>
      <circle cx="154" cy="117" r="1.4" fill="#2d1f14"/>
      <circle cx="159" cy="122" r="1.3" fill="#2d1f14"/>
      <path d="M 96 118 C 78 115, 62 117, 46 122" stroke="#3b281c" stroke-width="1.9" stroke-linecap="round"/>
      <path d="M 97 125 C 80 127, 66 131, 52 137" stroke="#3b281c" stroke-width="1.8" stroke-linecap="round"/>
      <path d="M 164 118 C 182 115, 198 117, 214 122" stroke="#3b281c" stroke-width="1.9" stroke-linecap="round"/>
      <path d="M 163 125 C 180 127, 194 131, 208 137" stroke="#3b281c" stroke-width="1.8" stroke-linecap="round"/>
    </g>

    <!-- Left Hooked Striped Paw Gripping Card Edge (flush at y=148) -->
    <g>
      <path d="M 24 148 C 22 134, 24 114, 38 108 C 52 102, 72 108, 76 124 C 79 135, 76 144, 72 148 Z" fill="#d97757" stroke="#2d1f14" stroke-width="3.0" stroke-linejoin="round"/>
      <!-- Paw stripes -->
      <path d="M 32 112 C 36 118, 41 122, 46 124 C 41 117, 38 112, 36 108 Z" fill="#2d1f14"/>
      <path d="M 52 106 C 54 114, 56 120, 58 124 C 59 116, 59 110, 58 106 Z" fill="#2d1f14"/>
      <!-- Plush cream toes hooked over edge -->
      <path d="M 26 148 C 25 137, 32 130, 42 130 C 50 130, 56 130, 64 132 C 72 134, 76 140, 73 148 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.6" stroke-linejoin="round"/>
      <path d="M 41 132 C 41 138, 40 143, 39 147 M 56 132 C 56 138, 56 143, 55 147" stroke="#2d1f14" stroke-width="2.2" stroke-linecap="round"/>
    </g>

    <!-- Right Hooked Striped Paw Gripping Card Edge (flush at y=148) -->
    <g>
      <path d="M 236 148 C 238 134, 236 114, 222 108 C 208 102, 188 108, 184 124 C 181 135, 184 144, 188 148 Z" fill="#d97757" stroke="#2d1f14" stroke-width="3.0" stroke-linejoin="round"/>
      <!-- Paw stripes -->
      <path d="M 228 112 C 224 118, 219 122, 214 124 C 219 117, 222 112, 224 108 Z" fill="#2d1f14"/>
      <path d="M 208 106 C 206 114, 204 120, 202 124 C 201 116, 201 110, 202 106 Z" fill="#2d1f14"/>
      <!-- Plush cream toes hooked over edge -->
      <path d="M 234 148 C 235 137, 228 130, 218 130 C 210 130, 204 130, 196 132 C 188 134, 184 140, 187 148 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.6" stroke-linejoin="round"/>
      <path d="M 219 132 C 219 138, 220 143, 221 147 M 204 132 C 204 138, 204 143, 205 147" stroke="#2d1f14" stroke-width="2.2" stroke-linecap="round"/>
    </g>
  </g>

  <!-- Crisp Baseline Grip Edge (Flush Beneath Paws Only) -->
  <path d="M 25 148 L 235 148" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round"/>
</svg>`;
    },

    /* -----------------------------------------------------------------------
       4. comicPanel1() — viewBox="0 0 400 280"
       Sunday Comic Panel 1 — "Tuesday 11:42 PM."
       Left shows chaotic vibrating notification bubbles ("BREAKING?",
       "TRADE HIM?!", 94 unread badge) & panic squiggles; right shows Razzle
       lounging unbothered in a sleek mid-century armchair sipping espresso
       with half-lidded calm. Generous clean breathing room at top margin.
       ----------------------------------------------------------------------- */
    comicPanel1: function () {
      return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 280" fill="none" role="img" aria-label="Comic Panel 1: Razzle calmly sipping espresso while notifications panic" class="rz-art rz-art--comic1">
  <defs>
    <clipPath id="rz-cp1-frame">
      <rect x="6" y="6" width="388" height="268" rx="14"/>
    </clipPath>
    <radialGradient id="rz-cp1-lamp" cx="72%" cy="38%" r="48%">
      <stop offset="0%" stop-color="#ffc857" stop-opacity="0.28"/>
      <stop offset="65%" stop-color="#f7efe5" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#ede0cf" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="rz-cp1-tail-clip">
      <path d="M 332 204 C 358 206, 376 190, 378 166 C 379 152, 368 144, 360 150 C 354 155, 362 162, 364 166 C 364 182, 350 194, 330 192 Z"/>
    </clipPath>
    <clipPath id="rz-cp1-eye-l">
      <ellipse cx="266" cy="119" rx="8.2" ry="9.4"/>
    </clipPath>
    <clipPath id="rz-cp1-eye-r">
      <ellipse cx="287" cy="119" rx="8.2" ry="9.4"/>
    </clipPath>
  </defs>

  <!-- Framed Sunday Comic Panel -->
  <g clip-path="url(#rz-cp1-frame)">
    <!-- Warm Editorial Dusk-Sand Interior -->
    <rect x="6" y="6" width="388" height="268" fill="#efe2d1"/>
    <!-- Subtle Warm Floor Strip -->
    <rect x="6" y="232" width="388" height="42" fill="#e5d5c3"/>
    <path d="M 6 232 L 394 232" stroke="#c4b5a5" stroke-width="1.5"/>

    <!-- Minimal Late-Night Window (Upper Right, Clean Negative Space Left Top) -->
    <g opacity="0.92">
      <rect x="318" y="24" width="56" height="72" rx="6" fill="#2d1f14" stroke="#2d1f14" stroke-width="2.2"/>
      <rect x="322" y="28" width="48" height="64" rx="4" fill="#3a291c"/>
      <!-- Crescent Moon & 2 Stars -->
      <path d="M 353 40 C 345 41, 342 50, 348 56 C 353 60, 360 58, 362 54 C 356 56, 350 51, 351 45 C 351.5 43, 352.2 41.2, 353 40 Z" fill="#ffc857"/>
      <circle cx="334" cy="44" r="1.4" fill="#f7efe5"/>
      <circle cx="339" cy="64" r="1.1" fill="#f7efe5" opacity="0.7"/>
      <path d="M 346 28 L 346 92 M 322 60 L 370 60" stroke="#2d1f14" stroke-width="2.0"/>
    </g>

    <!-- Warm Lamp Glow Aura Around Razzle -->
    <rect x="6" y="6" width="388" height="268" fill="url(#rz-cp1-lamp)"/>

    <!-- LEFT ZONE: CHAOTIC VIBRATING PANIC STORM -->
    <!-- Panic Squiggles & Stress Zigzags -->
    <path d="M 24 102 C 30 92, 38 110, 44 98 C 50 88, 56 104, 62 96" stroke="#e63946" stroke-width="2.0" stroke-linecap="round"/>
    <path d="M 152 72 L 160 62 L 158 74 L 168 66" stroke="#e63946" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M 34 176 L 26 168 M 36 186 L 24 186 M 116 174 L 126 168 M 118 186 L 128 186" stroke="#2d1f14" stroke-width="1.8" stroke-linecap="round"/>

    <!-- Mid-Century Side Table + Vibrating Phone -->
    <g>
      <path d="M 48 214 L 40 256 M 104 214 L 112 256" stroke="#5c4a3d" stroke-width="3.2" stroke-linecap="round"/>
      <rect x="34" y="206" width="84" height="10" rx="4" fill="#7a543c" stroke="#2d1f14" stroke-width="2.2"/>
      <!-- Buzzing Smartphone (slightly tilted mid-vibrate) -->
      <g transform="rotate(-7 76 196)">
        <rect x="58" y="186" width="36" height="20" rx="5" fill="#2d1f14"/>
        <rect x="62" y="189" width="28" height="14" rx="2.5" fill="#f2d5d8"/>
        <!-- Tiny red alert bar inside screen -->
        <rect x="65" y="192" width="14" height="3" rx="1.5" fill="#e63946"/>
        <rect x="65" y="197" width="20" height="2.5" rx="1.2" fill="#8a7565"/>
        <!-- 94 Unread Badge -->
        <circle cx="93" cy="186" r="9.5" fill="#e63946" stroke="#2d1f14" stroke-width="1.8"/>
        <text x="93" y="189.5" text-anchor="middle" font-family="Space Mono, monospace" font-size="8.5" font-weight="700" fill="#f7efe5">94</text>
      </g>
      <!-- Vibration Arcs -->
      <path d="M 46 190 C 43 195, 43 201, 46 206 M 40 187 C 36 194, 36 202, 40 209" stroke="#e63946" stroke-width="1.8" stroke-linecap="round"/>
      <path d="M 106 189 C 109 194, 109 200, 106 205 M 112 186 C 116 193, 116 201, 112 208" stroke="#e63946" stroke-width="1.8" stroke-linecap="round"/>
    </g>

    <!-- Cascading Panic Notification Bubbles (leaving top-left y<48 clean for typography) -->
    <!-- Bubble 1: BREAKING? -->
    <g class="rz-float" transform="rotate(-4 86 70)" style="transform-box: fill-box; transform-origin: 50% 50%;">
      <rect x="32" y="52" width="108" height="32" rx="10" fill="#f2d5d8" stroke="#2d1f14" stroke-width="2.2"/>
      <path d="M 64 84 L 58 94 L 74 84 Z" fill="#f2d5d8" stroke="#2d1f14" stroke-width="2.2" stroke-linejoin="round"/>
      <rect x="62" y="81" width="14" height="4" fill="#f2d5d8"/>
      <circle cx="44" cy="68" r="4" fill="#e63946"/>
      <text x="54" y="72" font-family="Space Mono, monospace" font-size="11.5" font-weight="700" fill="#2d1f14">BREAKING?</text>
    </g>

    <!-- Bubble 2: TRADE HIM?! -->
    <g transform="rotate(3 108 124)">
      <rect x="44" y="106" width="122" height="32" rx="10" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.2"/>
      <path d="M 78 138 L 74 148 L 90 138 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.2" stroke-linejoin="round"/>
      <rect x="76" y="135" width="15" height="4" fill="#f7efe5"/>
      <text x="105" y="126.5" text-anchor="middle" font-family="Space Mono, monospace" font-size="11.5" font-weight="700" fill="#2d1f14">TRADE HIM?!</text>
    </g>

    <!-- Bubble 3: Q · HAMMY?! -->
    <g transform="rotate(-2.5 84 166)">
      <rect x="34" y="153" width="94" height="25" rx="8" fill="#f5eacc" stroke="#2d1f14" stroke-width="2.0"/>
      <text x="81" y="169" text-anchor="middle" font-family="Space Mono, monospace" font-size="10" font-weight="700" fill="#7a3718">Q · HAMMY?!</text>
    </g>

    <!-- RIGHT ZONE: RAZZLE IN SLEEK MID-CENTURY ARMCHAIR -->
    <!-- Armchair Back Shell (Walnut + Warm Cream Cushion) -->
    <g>
      <!-- Tapered mid-century legs -->
      <path d="M 224 226 L 214 260 M 332 226 L 344 260" stroke="#3d2b1f" stroke-width="4.2" stroke-linecap="round"/>
      <!-- Walnut curved armchair back -->
      <path d="M 226 112 C 234 90, 324 88, 342 114 C 356 136, 354 198, 340 226 L 216 226 C 204 202, 212 138, 226 112 Z" fill="#5c4a3d" stroke="#2d1f14" stroke-width="2.8" stroke-linejoin="round"/>
      <!-- Plush cream inner cushion -->
      <path d="M 234 118 C 244 102, 316 102, 330 120 C 340 138, 338 192, 326 214 L 228 214 C 220 192, 224 138, 234 118 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.2"/>
    </g>

    <!-- Swaying Tail Peeking Off Armchair Side (Clipped Stripes) -->
    <g class="rz-tail" style="transform-box: fill-box; transform-origin: 12% 75%;">
      <path d="M 332 204 C 358 206, 376 190, 378 166 C 379 152, 368 144, 360 150 C 354 155, 362 162, 364 166 C 364 182, 350 194, 330 192 Z" fill="#d97757"/>
      <g clip-path="url(#rz-cp1-tail-clip)">
        <path d="M 352 188 L 364 206 L 372 200 L 358 184 Z" fill="#2d1f14"/>
        <path d="M 362 174 L 380 182 L 382 172 L 364 166 Z" fill="#2d1f14"/>
        <circle cx="364" cy="153" r="7.5" fill="#2d1f14"/>
      </g>
      <path d="M 332 204 C 358 206, 376 190, 378 166 C 379 152, 368 144, 360 150 C 354 155, 362 162, 364 166 C 364 182, 350 194, 330 192" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
    </g>

    <!-- Razzle Lounging Calmly in the Chair -->
    <g>
      <!-- Relaxed torso & flank stripes -->
      <path d="M 244 152 C 258 144, 296 144, 310 158 C 322 174, 318 208, 304 222 L 238 222 C 228 206, 230 166, 244 152 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.6"/>
      <!-- Cream belly -->
      <path d="M 254 164 C 268 160, 288 162, 298 176 C 304 190, 302 210, 294 220 L 248 220 C 244 202, 246 176, 254 164 Z" fill="#f7efe5"/>
      <!-- Subtle Bengal flank stripes -->
      <path d="M 237 180 C 244 181, 250 184, 253 188 C 246 189, 240 188, 235 186 Z" fill="#2d1f14"/>
      <path d="M 236 198 C 243 199, 249 202, 252 205 C 245 206, 239 206, 235 204 Z" fill="#2d1f14"/>
      <path d="M 315 180 C 308 181, 302 184, 299 188 C 306 189, 312 188, 317 186 Z" fill="#2d1f14"/>
      <path d="M 314 198 C 307 199, 301 202, 298 205 C 305 206, 311 206, 315 204 Z" fill="#2d1f14"/>
      <!-- Mustard Neckerchief -->
      <path d="M 252 150 C 266 164, 292 164, 304 150 C 304 162, 292 172, 276 172 C 262 172, 252 162, 252 150 Z" fill="#ffc857" stroke="#2d1f14" stroke-width="2.2"/>

      <!-- Left & Right Armchair Armrests + Seat Cushion -->
      <path d="M 206 184 C 206 174, 224 172, 230 182 L 232 226 L 208 226 Z" fill="#5c4a3d" stroke="#2d1f14" stroke-width="2.6" stroke-linejoin="round"/>
      <path d="M 326 182 C 326 172, 344 174, 344 184 L 342 226 L 322 226 Z" fill="#5c4a3d" stroke="#2d1f14" stroke-width="2.6" stroke-linejoin="round"/>
      <rect x="214" y="212" width="124" height="18" rx="6" fill="#7a543c" stroke="#2d1f14" stroke-width="2.6"/>

      <!-- Relaxed Right Paw Resting Casually on Right Armrest -->
      <path d="M 308 164 C 320 166, 334 170, 338 178 C 340 184, 330 188, 322 184" fill="#d97757" stroke="#2d1f14" stroke-width="2.4" stroke-linecap="round"/>
      <ellipse cx="332" cy="179" rx="9" ry="6.5" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.1"/>

      <!-- Cozy Crossed Paws Resting Naturally Over Front Seat Cushion -->
      <g>
        <path d="M 244 214 C 244 204, 260 202, 270 208 C 276 212, 276 220, 264 222 C 252 224, 244 220, 244 214 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.2"/>
        <path d="M 255 208 L 254 218 M 263 209 L 263 218" stroke="#2d1f14" stroke-width="1.6" stroke-linecap="round"/>
        <path d="M 276 212 C 282 204, 298 202, 306 210 C 310 216, 304 223, 292 223 C 280 223, 273 218, 276 212 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.2"/>
        <path d="M 288 208 L 288 219 M 296 209 L 297 219" stroke="#2d1f14" stroke-width="1.6" stroke-linecap="round"/>
      </g>

      <!-- Razzle's Head (Tilted Slightly, Unbothered Glancing Left at Panic) -->
      <g transform="rotate(-3 278 122)">
        <!-- Ears -->
        <path d="M 254 96 C 248 78, 234 78, 233 92 C 232 101, 239 110, 247 112 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.6" stroke-linejoin="round"/>
        <path d="M 250 96 C 246 86, 239 87, 239 94 C 239 99, 243 103, 247 105 Z" fill="#f0bda8"/>
        <path d="M 300 96 C 306 78, 320 78, 321 92 C 322 101, 315 110, 307 112 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.6" stroke-linejoin="round"/>
        <path d="M 304 96 C 308 86, 315 87, 315 94 C 315 99, 311 103, 307 105 Z" fill="#f0bda8"/>

        <!-- Head Contour -->
        <path d="M 244 108 C 245 88, 260 82, 277 82 C 294 82, 309 88, 310 108 C 314 114, 322 120, 322 128 C 322 134, 315 137, 310 138 C 313 144, 310 150, 302 153 C 292 156, 286 158, 277 158 C 268 158, 262 156, 252 153 C 244 150, 241 144, 244 138 C 239 137, 232 134, 232 128 C 232 120, 240 114, 244 108 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.6" stroke-linejoin="round"/>
        <!-- Cream Cheek Ruffs & Muzzle -->
        <path d="M 235 129 C 245 125, 256 129, 262 133 C 270 128, 284 128, 292 133 C 298 129, 309 125, 319 129 C 318 144, 304 156, 277 156 C 250 156, 236 144, 235 129 Z" fill="#f7efe5"/>
        <!-- Stripes -->
        <path d="M 277 82 C 280 90, 279 98, 277 103 C 275 98, 274 90, 277 82 Z" fill="#2d1f14"/>
        <path d="M 262 85 C 266 91, 268 96, 269 101 C 264 98, 260 93, 258 87 Z" fill="#2d1f14"/>
        <path d="M 292 85 C 288 91, 286 96, 285 101 C 290 98, 294 93, 296 87 Z" fill="#2d1f14"/>
        <path d="M 236 119 L 250 123 L 235 125 Z M 318 119 L 304 123 L 319 125 Z" fill="#2d1f14"/>

        <!-- Half-Lidded Eyes Glancing Calmly LEFT at the Panic -->
        <g class="rz-blink" style="transform-box: fill-box; transform-origin: 50% 50%;">
          <ellipse cx="266" cy="119" rx="8.2" ry="9.4" fill="#f7efe5"/>
          <g clip-path="url(#rz-cp1-eye-l)">
            <ellipse cx="262.5" cy="121.5" rx="3.5" ry="4.2" fill="#1a110a"/>
            <circle cx="263.8" cy="120" r="1.2" fill="#f7efe5"/>
            <path d="M 256 108 L 276 108 L 276 119.5 C 268 119, 262 118, 256 116.5 Z" fill="#d97757"/>
            <path d="M 257 117 C 263 118.5, 269 119.2, 275 119.5" stroke="#2d1f14" stroke-width="2.4" stroke-linecap="round"/>
          </g>
          <ellipse cx="266" cy="119" rx="8.2" ry="9.4" stroke="#2d1f14" stroke-width="2.1"/>

          <ellipse cx="287" cy="119" rx="8.2" ry="9.4" fill="#f7efe5"/>
          <g clip-path="url(#rz-cp1-eye-r)">
            <ellipse cx="283.5" cy="121.5" rx="3.5" ry="4.2" fill="#1a110a"/>
            <circle cx="284.8" cy="120" r="1.2" fill="#f7efe5"/>
            <path d="M 277 108 L 297 108 L 297 116.5 C 291 118, 285 119, 277 119.5 Z" fill="#d97757"/>
            <path d="M 278 119.5 C 284 119, 290 118, 296 116.5" stroke="#2d1f14" stroke-width="2.4" stroke-linecap="round"/>
          </g>
          <ellipse cx="287" cy="119" rx="8.2" ry="9.4" stroke="#2d1f14" stroke-width="2.1"/>
        </g>

        <!-- Nose & Zen Smirk -->
        <path d="M 271 131.5 C 273 129.5, 281 129.5, 283 131.5 C 284 133, 279.5 137.5, 277 137.5 C 274.5 137.5, 270 133, 271 131.5 Z" fill="#b84a39" stroke="#2d1f14" stroke-width="1.8"/>
        <path d="M 277 137.5 C 276 141.5, 271 143.5, 266 141.5 M 277 137.5 C 278.5 142, 285 144, 290 140" stroke="#2d1f14" stroke-width="2.0" stroke-linecap="round"/>
        <!-- Whiskers -->
        <path d="M 255 137 L 236 139 M 256 141 L 238 146 M 298 137 L 317 139 M 297 141 L 315 146" stroke="#3b281c" stroke-width="1.4" stroke-linecap="round"/>
      </g>

      <!-- Paw Holding Steaming Demitasse Espresso Cup & Saucer -->
      <g>
        <!-- Left arm bent holding cup up calmly -->
        <path d="M 244 166 C 230 174, 218 176, 214 166 C 210 158, 222 152, 232 158" fill="#d97757" stroke="#2d1f14" stroke-width="2.5" stroke-linecap="round"/>
        <ellipse cx="222" cy="166" rx="9" ry="7" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.2"/>
        <!-- Saucer & Espresso Cup -->
        <ellipse cx="212" cy="166" rx="16" ry="4.2" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.0"/>
        <path d="M 201 148 L 223 148 L 220 163 C 219 166, 216 167, 212 167 C 208 167, 205 166, 204 163 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.1" stroke-linejoin="round"/>
        <path d="M 202.5 155 L 221.5 155 L 221 160 L 203 160 Z" fill="#ffc857"/>
        <path d="M 222 152 C 228 152, 228 160, 221 160" stroke="#2d1f14" stroke-width="2.2" stroke-linecap="round"/>
        <ellipse cx="212" cy="148" rx="11" ry="3.2" fill="#2d1f14"/>
        <!-- Rising Peaceful Steam -->
        <path class="rz-steam" d="M 208 142 C 204 134, 212 126, 207 118" stroke="#d97757" stroke-width="2.0" stroke-linecap="round" opacity="0.7"/>
        <path class="rz-steam" style="animation-delay: -1.3s;" d="M 216 140 C 220 131, 212 124, 217 114" stroke="#c48d75" stroke-width="1.8" stroke-linecap="round" opacity="0.65"/>
      </g>
    </g>
  </g>

  <!-- Crisp Outer Editorial Comic Border -->
  <rect x="6" y="6" width="388" height="268" rx="14" stroke="#2d1f14" stroke-width="2.6"/>
</svg>`;
    },

    /* -----------------------------------------------------------------------
       5. comicPanel2() — viewBox="0 0 400 280"
       Sunday Comic Panel 2 — "Quiet Math."
       Razzle leans lazily over a clean drafting desk, one claw gently tapping
       a crisp valuation bridge diagram where modular data tiles (teal RB bar,
       cobalt QB line, terracotta WR chip, crimson IR tag) align effortlessly.
       Generous clean negative space at upper-left/top margin.
       ----------------------------------------------------------------------- */
    comicPanel2: function () {
      return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 280" fill="none" role="img" aria-label="Comic Panel 2: Razzle tapping a modular valuation bridge diagram on a drafting desk" class="rz-art rz-art--comic2">
  <defs>
    <clipPath id="rz-cp2-frame">
      <rect x="6" y="6" width="388" height="268" rx="14"/>
    </clipPath>
    <radialGradient id="rz-cp2-lamp-glow" cx="76%" cy="56%" r="54%">
      <stop offset="0%" stop-color="#ffc857" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#f3e8d9" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="rz-cp2-tail-clip">
      <path d="M 74 166 C 48 158, 34 134, 38 106 C 40 94, 52 90, 58 98 C 62 104, 52 110, 52 116 C 52 134, 62 148, 82 152 Z"/>
    </clipPath>
    <clipPath id="rz-cp2-eye-l">
      <ellipse cx="122" cy="108" rx="9" ry="10.2"/>
    </clipPath>
    <clipPath id="rz-cp2-eye-r">
      <ellipse cx="146" cy="108" rx="9" ry="10.2"/>
    </clipPath>
  </defs>

  <g clip-path="url(#rz-cp2-frame)">
    <!-- Clean Editorial Studio Wall -->
    <rect x="6" y="6" width="388" height="268" fill="#f3e8d9"/>
    <rect x="6" y="6" width="388" height="268" fill="url(#rz-cp2-lamp-glow)"/>

    <!-- Sleek Minimal Architect Lamp (Top-Right Edge, Keeping Top-Left Airy) -->
    <g>
      <path d="M 382 44 L 336 24 L 308 56" stroke="#2d1f14" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>
      <circle cx="336" cy="24" r="4" fill="#ffc857" stroke="#2d1f14" stroke-width="2"/>
      <path d="M 294 58 C 300 46, 318 46, 324 62 L 292 68 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.4" stroke-linejoin="round"/>
      <ellipse cx="308" cy="66" rx="14" ry="3.5" fill="#ffc857" opacity="0.85"/>
    </g>

    <!-- Swaying Tail Peeking Behind Razzle's Left Shoulder (Clipped Stripes) -->
    <g class="rz-tail" style="transform-box: fill-box; transform-origin: 85% 88%;">
      <path d="M 74 166 C 48 158, 34 134, 38 106 C 40 94, 52 90, 58 98 C 62 104, 52 110, 52 116 C 52 134, 62 148, 82 152 Z" fill="#d97757"/>
      <g clip-path="url(#rz-cp2-tail-clip)">
        <path d="M 36 122 L 56 120 L 56 130 L 36 132 Z" fill="#2d1f14"/>
        <path d="M 42 140 L 62 136 L 64 146 L 44 150 Z" fill="#2d1f14"/>
        <circle cx="52" cy="98" r="7" fill="#2d1f14"/>
      </g>
      <path d="M 74 166 C 48 158, 34 134, 38 106 C 40 94, 52 90, 58 98 C 62 104, 52 110, 52 116 C 52 134, 62 148, 82 152" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
    </g>

    <!-- Razzle Leaning Calmly Forward Behind Drafting Desk -->
    <g>
      <!-- Shoulders / Torso Leaning Forward -->
      <path d="M 70 176 C 72 140, 102 128, 138 130 C 174 132, 198 148, 202 178 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.8"/>
      <!-- Shoulder Stripes -->
      <path d="M 88 146 C 98 152, 104 160, 106 168 C 96 164, 88 158, 82 152 Z" fill="#2d1f14"/>
      <path d="M 184 148 C 176 154, 172 162, 170 170 C 178 166, 186 160, 192 154 Z" fill="#2d1f14"/>
      <!-- Mustard Neckerchief -->
      <path d="M 106 140 C 122 156, 152 156, 166 140 C 166 154, 152 164, 136 164 C 120 164, 106 154, 106 140 Z" fill="#ffc857" stroke="#2d1f14" stroke-width="2.4"/>

      <!-- Razzle's Focused-Chill Head Leaning Over Blueprint -->
      <g transform="rotate(4 134 108)">
        <!-- Ears -->
        <path d="M 106 80 C 98 60, 82 62, 82 78 C 82 88, 90 98, 99 100 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.8" stroke-linejoin="round"/>
        <path d="M 102 82 C 97 71, 89 72, 89 80 C 89 86, 94 91, 98 93 Z" fill="#f0bda8"/>
        <path d="M 162 80 C 170 60, 186 62, 186 78 C 186 88, 178 98, 169 100 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.8" stroke-linejoin="round"/>
        <path d="M 166 82 C 171 71, 179 72, 179 80 C 179 86, 174 91, 170 93 Z" fill="#f0bda8"/>

        <!-- Pencil Tucked Jauntily Behind Right Ear -->
        <g transform="rotate(18 176 74)">
          <rect x="158" y="68" width="44" height="6" rx="2" fill="#ffc857" stroke="#2d1f14" stroke-width="1.8"/>
          <path d="M 202 68 L 210 71 L 202 74 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="1.6" stroke-linejoin="round"/>
          <circle cx="209" cy="71" r="1.4" fill="#2d1f14"/>
          <rect x="154" y="68" width="6" height="6" rx="1.5" fill="#e63946" stroke="#2d1f14" stroke-width="1.6"/>
        </g>

        <!-- Head Shape -->
        <path d="M 96 96 C 97 72, 114 66, 134 66 C 154 66, 171 72, 172 96 C 176 103, 184 110, 184 118 C 184 124, 177 128, 171 129 C 174 135, 172 142, 163 145 C 152 149, 144 151, 134 151 C 124 151, 116 149, 105 145 C 96 142, 94 135, 97 129 C 91 128, 84 124, 84 118 C 84 110, 92 103, 96 96 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.8" stroke-linejoin="round"/>
        <!-- Cream cheek ruffs & muzzle -->
        <path d="M 87 119 C 98 114, 110 119, 118 123 C 126 118, 142 118, 150 123 C 158 119, 170 114, 181 119 C 180 135, 164 149, 134 149 C 104 149, 88 135, 87 119 Z" fill="#f7efe5"/>
        <!-- Forehead & Cheek Stripes -->
        <path d="M 134 66 C 137 76, 136 84, 134 90 C 132 84, 131 76, 134 66 Z" fill="#2d1f14"/>
        <path d="M 117 69 C 122 76, 124 82, 125 87 C 120 84, 115 78, 113 71 Z" fill="#2d1f14"/>
        <path d="M 151 69 C 146 76, 144 82, 143 87 C 148 84, 153 78, 155 71 Z" fill="#2d1f14"/>
        <path d="M 88 108 L 103 112 L 87 114 Z M 180 108 L 165 112 L 181 114 Z" fill="#2d1f14"/>

        <!-- Half-Lidded Eyes Looking Down-Right at Valuation Bridge -->
        <g class="rz-blink" style="transform-box: fill-box; transform-origin: 50% 50%;">
          <ellipse cx="122" cy="108" rx="9" ry="10.2" fill="#f7efe5"/>
          <g clip-path="url(#rz-cp2-eye-l)">
            <ellipse cx="125" cy="113" rx="3.9" ry="4.4" fill="#1a110a"/>
            <circle cx="126.5" cy="111.2" r="1.3" fill="#f7efe5"/>
            <path d="M 110 96 L 134 96 L 134 109 C 126 108.5, 118 107.5, 110 106 Z" fill="#d97757"/>
            <path d="M 111 106.5 C 118 107.8, 125 108.8, 133 109" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round"/>
          </g>
          <ellipse cx="122" cy="108" rx="9" ry="10.2" stroke="#2d1f14" stroke-width="2.2"/>

          <ellipse cx="146" cy="108" rx="9" ry="10.2" fill="#f7efe5"/>
          <g clip-path="url(#rz-cp2-eye-r)">
            <ellipse cx="149" cy="113" rx="3.9" ry="4.4" fill="#1a110a"/>
            <circle cx="150.5" cy="111.2" r="1.3" fill="#f7efe5"/>
            <path d="M 134 96 L 158 96 L 158 106 C 150 107.5, 142 108.5, 134 109 Z" fill="#d97757"/>
            <path d="M 135 109 C 143 108.5, 150 107.5, 157 106" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round"/>
          </g>
          <ellipse cx="146" cy="108" rx="9" ry="10.2" stroke="#2d1f14" stroke-width="2.2"/>
        </g>

        <!-- Nose & Quiet Knowing Smirk -->
        <path d="M 127.5 122 C 130 119.8, 138 119.8, 140.5 122 C 141.5 123.6, 136.5 128.5, 134 128.5 C 131.5 128.5, 126.5 123.6, 127.5 122 Z" fill="#b84a39" stroke="#2d1f14" stroke-width="1.9"/>
        <path d="M 134 128.5 C 133 133, 127 135, 122 133 M 134 128.5 C 135.5 133.5, 143 135.5, 149 131" stroke="#2d1f14" stroke-width="2.1" stroke-linecap="round"/>
        <path d="M 110 128 L 90 130 M 111 133 L 92 138 M 158 128 L 178 130 M 157 133 L 176 138" stroke="#3b281c" stroke-width="1.4" stroke-linecap="round"/>
      </g>
    </g>

    <!-- FOREGROUND CLEAN DRAFTING DESK -->
    <path d="M 6 174 L 394 174 L 394 274 L 6 274 Z" fill="#e5d5c3"/>
    <path d="M 6 174 L 394 174" stroke="#2d1f14" stroke-width="2.6"/>

    <!-- Crisp Drafting Mat & Valuation Bridge Blueprint -->
    <rect x="26" y="182" width="348" height="82" rx="8" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.2"/>
    <!-- Subtle editorial grid hairlines -->
    <path d="M 26 208 L 374 208 M 26 236 L 374 236 M 114 182 L 114 264 M 202 182 L 202 264 M 290 182 L 290 264" stroke="#c4b5a5" stroke-width="1" stroke-dasharray="3 3" opacity="0.65"/>

    <!-- MODULAR DATA TILES ALIGNING ON THE VALUATION BRIDGE -->
    <!-- Dashed Bridge Spine Connecting the 4 Tiles -->
    <path d="M 88 224 L 318 224" stroke="#2d1f14" stroke-width="2.0" stroke-dasharray="5 4"/>

    <!-- Tile 1: Cobalt QB Line Module (#5b7fff) -->
    <g>
      <rect x="38" y="194" width="66" height="58" rx="7" fill="#dde4f7" stroke="#2d1f14" stroke-width="2.0"/>
      <rect x="38" y="194" width="66" height="6" rx="2" fill="#5b7fff"/>
      <rect x="44" y="204" width="22" height="12" rx="3" fill="#5b7fff"/>
      <text x="55" y="213" text-anchor="middle" font-family="Space Mono, monospace" font-size="8" font-weight="700" fill="#f7efe5">QB</text>
      <!-- Ascending cobalt sparkline with ink-bordered dots -->
      <path d="M 46 242 L 60 235 L 75 238 L 94 222" stroke="#5b7fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
      <circle cx="46" cy="242" r="2.8" fill="#5b7fff" stroke="#2d1f14" stroke-width="1.3"/>
      <circle cx="60" cy="235" r="2.8" fill="#5b7fff" stroke="#2d1f14" stroke-width="1.3"/>
      <circle cx="75" cy="238" r="2.8" fill="#5b7fff" stroke="#2d1f14" stroke-width="1.3"/>
      <circle cx="94" cy="222" r="3.2" fill="#5b7fff" stroke="#2d1f14" stroke-width="1.4"/>
    </g>

    <!-- Tile 2: Teal RB Bar Module (#2ec4b6) -->
    <g>
      <rect x="118" y="194" width="70" height="58" rx="7" fill="#d9efec" stroke="#2d1f14" stroke-width="2.0"/>
      <rect x="118" y="194" width="70" height="6" rx="2" fill="#2ec4b6"/>
      <rect x="124" y="204" width="22" height="12" rx="3" fill="#2ec4b6"/>
      <text x="135" y="213" text-anchor="middle" font-family="Space Mono, monospace" font-size="8" font-weight="700" fill="#1a110a">RB</text>
      <!-- Crisp ink-bordered rising bars -->
      <rect x="126" y="234" width="10" height="12" rx="2" fill="#2ec4b6" stroke="#2d1f14" stroke-width="1.5"/>
      <rect x="140" y="227" width="10" height="19" rx="2" fill="#2ec4b6" stroke="#2d1f14" stroke-width="1.5"/>
      <rect x="154" y="220" width="10" height="26" rx="2" fill="#2ec4b6" stroke="#2d1f14" stroke-width="1.5"/>
      <rect x="168" y="212" width="11" height="34" rx="2" fill="#2ec4b6" stroke="#2d1f14" stroke-width="1.5"/>
    </g>

    <!-- Tile 3: Terracotta WR Chip (#d97757) — Crisp Rounded Offset Shadow, Unobstructed Badge -->
    <g class="rz-float" style="transform-box: fill-box; transform-origin: 50% 50%;">
      <rect x="207" y="196" width="74" height="55" rx="7" fill="#2d1f14" opacity="0.18"/>
      <rect x="204" y="193" width="74" height="55" rx="7" fill="#f7e4d8" stroke="#2d1f14" stroke-width="2.2"/>
      <rect x="204" y="193" width="74" height="6" rx="2" fill="#d97757"/>
      <rect x="211" y="204" width="22" height="12" rx="3" fill="#d97757"/>
      <text x="222" y="213" text-anchor="middle" font-family="Space Mono, monospace" font-size="8" font-weight="700" fill="#f7efe5">WR</text>
      <text x="241" y="233" text-anchor="middle" font-family="Space Mono, monospace" font-size="12" font-weight="700" fill="#2d1f14">-19%</text>
      <text x="241" y="242" text-anchor="middle" font-family="Space Mono, monospace" font-size="7" font-weight="700" fill="#7a3718">MISPRICED</text>
    </g>

    <!-- Tile 4: Crimson IR Tag (#e63946) + Mustard Bridge Verdict Pill -->
    <g>
      <g transform="rotate(4 328 206)">
        <rect x="294" y="193" width="66" height="24" rx="6" fill="#f2d5d8" stroke="#2d1f14" stroke-width="2.0"/>
        <circle cx="305" cy="205" r="4" fill="#e63946"/>
        <text x="331" y="208.5" text-anchor="middle" font-family="Space Mono, monospace" font-size="9.5" font-weight="700" fill="#9b3232">IR · 0%</text>
      </g>
      <!-- Mustard Aligned Verdict Tag -->
      <rect x="294" y="226" width="66" height="25" rx="6" fill="#ffc857" stroke="#2d1f14" stroke-width="2.0"/>
      <text x="327" y="242" text-anchor="middle" font-family="Space Mono, monospace" font-size="9.5" font-weight="700" fill="#2d1f14">BUY LOW</text>
    </g>

    <!-- Razzle's Left Forearm Resting Cleanly on Desk Edge -->
    <g>
      <path d="M 66 164 C 58 174, 62 185, 78 185 L 106 185 C 114 185, 114 172, 102 170 L 84 168 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.6" stroke-linejoin="round"/>
      <path d="M 74 172 L 72 183 M 86 172 L 85 183" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round"/>
      <ellipse cx="107" cy="178" rx="11" ry="8" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.2"/>
    </g>

    <!-- Razzle's Right Paw Reaching Out & One Claw Gently Tapping Top Crest of WR Tile -->
    <g>
      <path d="M 164 154 C 180 156, 198 164, 212 176 C 218 181, 214 192, 202 190 C 186 186, 174 178, 158 172" fill="#d97757" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
      <!-- Striped wrist -->
      <path d="M 179 161 L 175 173 M 191 167 L 187 178" stroke="#2d1f14" stroke-width="2.8" stroke-linecap="round"/>
      <!-- Paw + Single Extended Tap Claw Hovering/Tapping Top Border of Tile 3 -->
      <path d="M 198 173 C 207 169, 220 173, 222 182 C 223 189, 212 194, 202 191 C 195 189, 193 177, 198 173 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.3"/>
      <!-- Tapered Espresso Claw Tapping Top Edge (y=192) -->
      <path d="M 220 183 C 225 185, 228 188, 229 192 C 224 191, 220 189, 217 186 Z" fill="#2d1f14"/>
      <!-- Crisp Editorial "Tap" Motion Ticks Above Top Border -->
      <path d="M 234 182 L 240 178 M 237 188 L 245 187 M 234 193 L 240 197" stroke="#d97757" stroke-width="2.0" stroke-linecap="round"/>
    </g>

    <!-- Half-Empty Espresso Cup on Right Desk Corner -->
    <g>
      <path d="M 340 144 L 368 144 L 365 170 C 364 174, 360 176, 354 176 C 348 176, 344 174, 343 170 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.2" stroke-linejoin="round"/>
      <path d="M 366 150 C 374 150, 374 162, 366 162" stroke="#2d1f14" stroke-width="2.4" stroke-linecap="round"/>
      <rect x="342" y="156" width="24" height="7" fill="#ffc857"/>
      <ellipse cx="354" cy="144" rx="14" ry="3.8" fill="#2d1f14"/>
      <path class="rz-steam" d="M 352 138 C 349 130, 356 123, 352 115" stroke="#d97757" stroke-width="1.8" stroke-linecap="round" opacity="0.6"/>
    </g>
  </g>

  <rect x="6" y="6" width="388" height="268" rx="14" stroke="#2d1f14" stroke-width="2.6"/>
</svg>`;
    },

    /* -----------------------------------------------------------------------
       6. comicPanel3() — viewBox="0 0 400 280"
       Sunday Comic Panel 3 — "Sunday 1:00 PM."
       Razzle leaning back with tiny dark sunglasses tipped halfway down his
       nose, casually sliding a clean trade slip ("ACCEPTED") across the table
       next to a golden trophy mug. Generous sunlit negative space at top-left.
       ----------------------------------------------------------------------- */
    comicPanel3: function () {
      return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 280" fill="none" role="img" aria-label="Comic Panel 3: Razzle in tipped shades sliding an ACCEPTED trade slip beside a golden trophy mug" class="rz-art rz-art--comic3">
  <defs>
    <clipPath id="rz-cp3-frame">
      <rect x="6" y="6" width="388" height="268" rx="14"/>
    </clipPath>
    <clipPath id="rz-cp3-eye-l">
      <ellipse cx="183" cy="98" rx="9" ry="9.5"/>
    </clipPath>
    <clipPath id="rz-cp3-eye-r">
      <ellipse cx="211" cy="98" rx="9" ry="9.5"/>
    </clipPath>
  </defs>

  <g clip-path="url(#rz-cp3-frame)">
    <!-- Warm Sunlit Sunday Afternoon Backdrop -->
    <rect x="6" y="6" width="388" height="268" fill="#f4e8d6"/>
    <!-- Editorial Diagonal Sunday Sunbeams (clean airy upper-left) -->
    <path d="M 18 6 L 116 6 L 236 196 L 138 196 Z" fill="#ffc857" opacity="0.14"/>
    <path d="M 146 6 L 204 6 L 324 196 L 266 196 Z" fill="#ffc857" opacity="0.10"/>

    <!-- Sleek Mid-Century Chair Back Behind Razzle -->
    <path d="M 134 120 C 142 104, 252 104, 260 120 L 266 192 L 128 192 Z" fill="#7a543c" stroke="#2d1f14" stroke-width="2.6" stroke-linejoin="round"/>
    <path d="M 142 127 C 150 115, 244 115, 252 127 L 256 186 L 138 186 Z" fill="#5c4a3d"/>

    <!-- Razzle Leaning Back in Peak Victory Chill -->
    <g>
      <!-- Relaxed Torso & Cream Chest -->
      <path d="M 142 146 C 158 134, 236 134, 252 146 C 262 162, 264 188, 258 196 L 136 196 C 130 186, 132 160, 142 146 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.8"/>
      <path d="M 164 152 C 178 148, 216 148, 230 152 C 238 166, 238 186, 234 196 L 160 196 C 156 186, 156 166, 164 152 Z" fill="#f7efe5"/>
      <!-- Left Arm Tucked Coolly Behind Head (Sleek Silhouette) -->
      <path d="M 148 152 C 126 144, 118 118, 132 94 C 138 84, 150 86, 154 96 C 144 108, 144 122, 154 134" fill="#d97757" stroke="#2d1f14" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 127 115 L 138 117 M 130 129 L 141 127" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round"/>

      <!-- Mustard Neckerchief -->
      <path d="M 164 140 C 180 156, 214 156, 230 140 C 230 154, 216 164, 197 164 C 178 164, 164 154, 164 140 Z" fill="#ffc857" stroke="#2d1f14" stroke-width="2.4"/>
      <ellipse cx="197" cy="160" rx="7.5" ry="5.5" fill="#ffc857" stroke="#2d1f14" stroke-width="2.2"/>

      <!-- Razzle's Head (Tipped Back Coolly with Sunglasses Halfway Down Nose!) -->
      <g transform="rotate(-4 197 104)">
        <!-- Ears -->
        <path d="M 168 74 C 160 54, 144 56, 144 72 C 144 82, 152 92, 161 94 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.8" stroke-linejoin="round"/>
        <path d="M 164 76 C 159 65, 151 66, 151 74 C 151 80, 156 85, 160 87 Z" fill="#f0bda8"/>
        <path d="M 226 74 C 234 54, 250 56, 250 72 C 250 82, 242 92, 233 94 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.8" stroke-linejoin="round"/>
        <path d="M 230 76 C 235 65, 243 66, 243 74 C 243 80, 238 85, 234 87 Z" fill="#f0bda8"/>

        <!-- Head Base -->
        <path d="M 158 90 C 159 66, 177 60, 197 60 C 217 60, 235 66, 236 90 C 240 98, 248 104, 248 113 C 248 120, 241 123, 235 124 C 238 130, 235 137, 226 140 C 216 144, 207 146, 197 146 C 187 146, 178 144, 168 140 C 159 137, 156 130, 159 124 C 153 123, 146 120, 146 113 C 146 104, 154 98, 158 90 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.8" stroke-linejoin="round"/>
        <!-- Cream Cheek Ruffs & Muzzle -->
        <path d="M 149 114 C 160 110, 173 114, 181 118 C 189 113, 205 113, 213 118 C 221 114, 234 110, 245 114 C 244 130, 227 144, 197 144 C 167 144, 150 130, 149 114 Z" fill="#f7efe5"/>
        <!-- Bengal Stripes -->
        <path d="M 197 60 C 200 70, 199 78, 197 84 C 195 78, 194 70, 197 60 Z" fill="#2d1f14"/>
        <path d="M 180 63 C 185 70, 187 76, 188 81 C 183 78, 178 72, 176 65 Z" fill="#2d1f14"/>
        <path d="M 214 63 C 209 70, 207 76, 206 81 C 211 78, 216 72, 218 65 Z" fill="#2d1f14"/>
        <path d="M 150 103 L 165 107 L 149 109 Z M 244 103 L 229 107 L 245 109 Z" fill="#2d1f14"/>

        <!-- Half-Lidded Eyes Peering Calmly OVER the Tipped Shades -->
        <g class="rz-blink" style="transform-box: fill-box; transform-origin: 50% 50%;">
          <ellipse cx="183" cy="98" rx="9" ry="9.5" fill="#f7efe5"/>
          <g clip-path="url(#rz-cp3-eye-l)">
            <ellipse cx="184" cy="100.5" rx="3.8" ry="4.2" fill="#1a110a"/>
            <circle cx="185.5" cy="99" r="1.2" fill="#f7efe5"/>
            <path d="M 172 86 L 194 86 L 194 97.5 C 186 97, 179 96, 172 94.5 Z" fill="#d97757"/>
            <path d="M 173 95 C 180 96.4, 186 97.2, 193 97.5" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round"/>
          </g>
          <ellipse cx="183" cy="98" rx="9" ry="9.5" stroke="#2d1f14" stroke-width="2.1"/>

          <ellipse cx="211" cy="98" rx="9" ry="9.5" fill="#f7efe5"/>
          <g clip-path="url(#rz-cp3-eye-r)">
            <ellipse cx="212" cy="100.5" rx="3.8" ry="4.2" fill="#1a110a"/>
            <circle cx="213.5" cy="99" r="1.2" fill="#f7efe5"/>
            <path d="M 200 86 L 222 86 L 222 94.5 C 215 96, 208 97, 200 97.5 Z" fill="#d97757"/>
            <path d="M 201 97.5 C 208 97.2, 214 96.2, 221 94.5" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round"/>
          </g>
          <ellipse cx="211" cy="98" rx="9" ry="9.5" stroke="#2d1f14" stroke-width="2.1"/>
        </g>

        <!-- TINY DARK SUNGLASSES TIPPED HALFWAY DOWN HIS NOSE -->
        <g>
          <!-- Temple arms angling slightly upward toward ears -->
          <path d="M 164 106 L 154 96 M 230 106 L 240 96" stroke="#2d1f14" stroke-width="2.4" stroke-linecap="round"/>
          <!-- Left dark rectangular-wayfarer lens -->
          <path d="M 163 103 L 191 104 C 191 113, 186 117, 177 117 C 168 117, 163 113, 163 103 Z" fill="#1a110a" stroke="#2d1f14" stroke-width="2.2" stroke-linejoin="round"/>
          <!-- Right lens -->
          <path d="M 203 104 L 231 103 C 231 113, 226 117, 217 117 C 208 117, 203 113, 203 104 Z" fill="#1a110a" stroke="#2d1f14" stroke-width="2.2" stroke-linejoin="round"/>
          <!-- Bridge -->
          <path d="M 191 105 C 195 103, 199 103, 203 105" stroke="#2d1f14" stroke-width="2.4" stroke-linecap="round"/>
          <!-- Crisp Diagonal Lens Glare & Mustard Hinge Dots -->
          <path d="M 171 105 L 167 114 M 176 105 L 173 111 M 211 105 L 207 114 M 216 105 L 213 111" stroke="#f7efe5" stroke-width="1.6" stroke-linecap="round" opacity="0.65"/>
          <circle cx="166" cy="106" r="1.2" fill="#ffc857"/>
          <circle cx="228" cy="106" r="1.2" fill="#ffc857"/>
        </g>

        <!-- Nose Peeking Just Below Shades + Satisfied Victory Smirk -->
        <path d="M 191 119.5 C 193 117.5, 201 117.5, 203 119.5 C 204 121, 199.5 125.5, 197 125.5 C 194.5 125.5, 190 121, 191 119.5 Z" fill="#b84a39" stroke="#2d1f14" stroke-width="1.9"/>
        <path d="M 197 125.5 C 196 130, 189 132, 183 129.5 M 197 125.5 C 198.5 131, 208 133.5, 215 127.5" stroke="#2d1f14" stroke-width="2.2" stroke-linecap="round"/>
        <path d="M 213 125 C 216 126.2, 216.5 129, 214.5 130.5" stroke="#2d1f14" stroke-width="1.6" stroke-linecap="round"/>
        <!-- Whiskers -->
        <path d="M 173 124 L 152 126 M 174 129 L 154 134 M 221 124 L 242 126 M 220 129 L 240 134" stroke="#3b281c" stroke-width="1.4" stroke-linecap="round"/>
      </g>
    </g>

    <!-- FOREGROUND SUNDAY CAFE / WAR-ROOM TABLE -->
    <rect x="6" y="186" width="388" height="88" fill="#e5d5c3"/>
    <path d="M 6 186 L 394 186" stroke="#2d1f14" stroke-width="2.6"/>

    <!-- Mini Vintage Football Paperweight (Left Foreground) -->
    <g transform="rotate(-12 66 226)">
      <ellipse cx="66" cy="226" rx="28" ry="17" fill="#9e472a" stroke="#2d1f14" stroke-width="2.4"/>
      <path d="M 48 214 C 50 223, 52 232, 54 239 M 78 213 C 80 222, 82 231, 84 238" stroke="#f7efe5" stroke-width="3.2" stroke-linecap="round"/>
      <path d="M 57 224 L 75 224 M 61 220 L 61 228 M 66 220 L 66 228 M 71 220 L 71 228" stroke="#f7efe5" stroke-width="1.7" stroke-linecap="round"/>
    </g>

    <!-- Crisp Slide Motion Lines Behind the Trade Slip -->
    <path d="M 224 198 L 246 196 M 234 206 L 254 204 M 238 215 L 252 214" stroke="#8a7565" stroke-width="1.8" stroke-linecap="round"/>

    <!-- CLEAN TRADE SLIP ("ACCEPTED") SLIDING ACROSS TABLE -->
    <g transform="rotate(-5 186 226)">
      <!-- Tactile comic offset shadow -->
      <rect x="131" y="198" width="118" height="62" rx="7" fill="#2d1f14" opacity="0.18"/>
      <rect x="127" y="194" width="118" height="62" rx="7" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.3"/>
      <!-- Slip Header & Player Exchange Schematic -->
      <text x="137" y="208" font-family="Space Mono, monospace" font-size="7.5" font-weight="700" fill="#8a7565">TRADE OFFER · #14</text>
      <circle cx="141" cy="219" r="3.5" fill="#d97757"/>
      <rect x="148" y="216.5" width="30" height="4.5" rx="2" fill="#c4b5a5"/>
      <text x="185" y="222" text-anchor="middle" font-family="Space Mono, monospace" font-size="9" font-weight="700" fill="#2d1f14">⇄</text>
      <circle cx="195" cy="219" r="3.5" fill="#2ec4b6"/>
      <rect x="202" y="216.5" width="32" height="4.5" rx="2" fill="#c4b5a5"/>

      <!-- Bold Tilted ACCEPTED Stamp -->
      <g transform="rotate(-4 186 240)">
        <rect x="143" y="229" width="86" height="20" rx="4" fill="#d9efec" stroke="#2e7d52" stroke-width="2.0"/>
        <text x="186" y="242.5" text-anchor="middle" font-family="Space Mono, monospace" font-size="11" font-weight="700" letter-spacing="0.8" fill="#2e7d52">ACCEPTED</text>
      </g>
    </g>

    <!-- Razzle's Right Paw Casually Sliding the Trade Slip -->
    <g>
      <path d="M 246 158 C 262 170, 262 192, 250 204 C 244 210, 234 206, 232 196 C 231 188, 236 178, 238 172" fill="#d97757" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 244 176 L 254 178 M 242 187 L 252 190" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round"/>
      <ellipse cx="239" cy="203" rx="12" ry="8.5" transform="rotate(-14 239 203)" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.3"/>
      <path d="M 233 201 L 229 206 M 238 204 L 235 209" stroke="#2d1f14" stroke-width="1.8" stroke-linecap="round"/>
    </g>

    <!-- GOLDEN TROPHY MUG (Right Foreground) -->
    <g>
      <!-- Subtle Floating Victory Sparkles -->
      <g class="rz-float" style="transform-box: fill-box; transform-origin: 50% 50%;">
        <path d="M 294 148 L 296 154 L 302 156 L 296 158 L 294 164 L 292 158 L 286 156 L 292 154 Z" fill="#ffc857" stroke="#2d1f14" stroke-width="1.2" stroke-linejoin="round"/>
        <path d="M 366 158 L 367.5 162 L 371.5 163.5 L 367.5 165 L 366 169 L 364.5 165 L 360.5 163.5 L 364.5 162 Z" fill="#ffc857" stroke="#2d1f14" stroke-width="1.1" stroke-linejoin="round"/>
      </g>
      <!-- Steam rising calmly -->
      <path class="rz-steam" d="M 322 158 C 318 148, 326 140, 321 130" stroke="#d97757" stroke-width="2.0" stroke-linecap="round" opacity="0.65"/>
      <path class="rz-steam" style="animation-delay: -1.4s;" d="M 334 156 C 338 146, 330 138, 335 128" stroke="#c48d75" stroke-width="1.8" stroke-linecap="round" opacity="0.6"/>

      <!-- Trophy Mug Double Handles -->
      <path d="M 304 176 C 288 176, 288 206, 307 206" stroke="#2d1f14" stroke-width="6.5" stroke-linecap="round"/>
      <path d="M 304 176 C 288 176, 288 206, 307 206" stroke="#ffc857" stroke-width="2.6" stroke-linecap="round"/>
      <path d="M 352 176 C 368 176, 368 206, 349 206" stroke="#2d1f14" stroke-width="6.5" stroke-linecap="round"/>
      <path d="M 352 176 C 368 176, 368 206, 349 206" stroke="#ffc857" stroke-width="2.6" stroke-linecap="round"/>

      <!-- Trophy Pedestal Base -->
      <path d="M 318 224 L 338 224 L 344 238 L 312 238 Z" fill="#e0a32b" stroke="#2d1f14" stroke-width="2.3" stroke-linejoin="round"/>
      <rect x="304" y="236" width="48" height="10" rx="3.5" fill="#5c4a3d" stroke="#2d1f14" stroke-width="2.3"/>
      <rect x="317" y="239" width="22" height="4" rx="1.5" fill="#ffc857"/>

      <!-- Golden Cup Body -->
      <path d="M 302 166 L 354 166 L 348 212 C 346 222, 338 226, 328 226 C 318 226, 310 222, 308 212 Z" fill="#ffc857" stroke="#2d1f14" stroke-width="2.5" stroke-linejoin="round"/>
      <!-- Warm gold specular & shading -->
      <path d="M 310 172 L 317 172 L 314 214 L 309 212 Z" fill="#fff4cc" opacity="0.72"/>
      <path d="M 342 172 L 351 172 L 346 214 L 338 218 Z" fill="#e0a32b" opacity="0.75"/>
      <!-- Cup Rim & Espresso -->
      <ellipse cx="328" cy="166" rx="26" ry="6" fill="#2d1f14" stroke="#2d1f14" stroke-width="2.2"/>
      <ellipse cx="328" cy="166.8" rx="21" ry="3.6" fill="#5c3824"/>
      <!-- #1 Emblem -->
      <text x="328" y="202" text-anchor="middle" font-family="Space Mono, monospace" font-size="14" font-weight="700" fill="#2d1f14">#1</text>
    </g>
  </g>

  <rect x="6" y="6" width="388" height="268" rx="14" stroke="#2d1f14" stroke-width="2.6"/>
</svg>`;
    },

    /* -----------------------------------------------------------------------
       7. warRoomTiger() — viewBox="0 0 420 300"
       Designed specifically for the Deep Espresso War Room (#1a110a)!
       Razzle standing relaxed beside a glowing terracotta/mustard chalk
       X's-and-O's playboard with warm terracotta/mustard rim-lighting along
       his ears, stripes, shoulder, tail, and whiskers — calm Chief of Staff.
       ----------------------------------------------------------------------- */
    warRoomTiger: function () {
      return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 300" fill="none" role="img" aria-label="Razzle in the Deep Espresso War Room beside a glowing chalk playboard" class="rz-art rz-art--warroom">
  <defs>
    <radialGradient id="rz-wr-ambient" cx="46%" cy="46%" r="52%">
      <stop offset="0%" stop-color="#d97757" stop-opacity="0.22"/>
      <stop offset="50%" stop-color="#ffc857" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="#1a110a" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="rz-wr-board" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#291c13"/>
      <stop offset="100%" stop-color="#1e140d"/>
    </linearGradient>
    <filter id="rz-wr-chalk-glow" x="-15%" y="-15%" width="130%" height="130%">
      <feGaussianBlur stdDeviation="2.2" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <clipPath id="rz-wr-tail-clip">
      <path d="M 352 222 C 378 224, 398 206, 402 180 C 405 162, 394 148, 384 156 C 378 162, 386 168, 388 176 C 388 196, 372 210, 348 208 Z"/>
    </clipPath>
    <clipPath id="rz-wr-head-clip">
      <path d="M 284 88 C 285 62, 304 54, 326 54 C 348 54, 367 62, 368 88 C 373 96, 382 103, 382 112 C 382 119, 374 123, 368 124 C 371 131, 368 138, 358 142 C 347 146, 338 148, 326 148 C 314 148, 305 146, 294 142 C 284 138, 281 131, 284 124 C 278 123, 270 119, 270 112 C 270 103, 279 96, 284 88 Z"/>
    </clipPath>
    <clipPath id="rz-wr-eye-l">
      <ellipse cx="310" cy="100" rx="10" ry="11.2"/>
    </clipPath>
    <clipPath id="rz-wr-eye-r">
      <ellipse cx="340" cy="100" rx="10" ry="11.2"/>
    </clipPath>
  </defs>

  <!-- Warm War-Room Lamp Ambient Halo -->
  <ellipse cx="205" cy="145" rx="196" ry="134" fill="url(#rz-wr-ambient)"/>

  <!-- Ground Rim Line -->
  <ellipse cx="212" cy="278" rx="180" ry="9" fill="#0d0805" opacity="0.45"/>
  <path d="M 32 278 L 392 278" stroke="#d97757" stroke-width="1.6" stroke-linecap="round" opacity="0.45"/>

  <!-- GLOWING TERRACOTTA / MUSTARD CHALK X's-AND-O's PLAYBOARD -->
  <g>
    <!-- Minimalist Brass / Walnut Easel Legs -->
    <path d="M 52 222 L 42 278 M 212 222 L 222 278 M 132 222 L 132 276" stroke="#5c4a3d" stroke-width="4.5" stroke-linecap="round"/>
    <path d="M 52 222 L 42 278 M 212 222 L 222 278" stroke="#d97757" stroke-width="1.2" stroke-linecap="round" opacity="0.55"/>

    <!-- Playboard Chassis with Warm Rim Trim -->
    <rect x="20" y="28" width="224" height="196" rx="12" fill="url(#rz-wr-board)" stroke="#6e5340" stroke-width="3.0"/>
    <!-- Subtle luminous top-edge rim -->
    <path d="M 32 29.5 L 232 29.5" stroke="#ffc857" stroke-width="1.8" stroke-linecap="round" opacity="0.72"/>
    <rect x="28" y="36" width="208" height="178" rx="7" fill="#1d130c" stroke="#3b281c" stroke-width="1.4"/>

    <!-- Subtle Yardage Hash Lines -->
    <path d="M 34 86 L 230 86 M 34 134 L 230 134 M 34 182 L 230 182" stroke="#5c4a3d" stroke-width="1.1" stroke-dasharray="4 6" opacity="0.5"/>

    <!-- Glowing Chalk Football Play Diagram -->
    <g filter="url(#rz-wr-chalk-glow)">
      <!-- Coverage Zone Oval (Soft Mustard Chalk) -->
      <ellipse cx="148" cy="76" rx="54" ry="22" stroke="#ffc857" stroke-width="1.6" stroke-dasharray="5 4" opacity="0.65"/>

      <!-- Defensive X's (Teal & Cream Chalk) -->
      <g stroke="#2ec4b6" stroke-width="2.4" stroke-linecap="round">
        <path d="M 56 68 L 68 80 M 68 68 L 56 80"/>
        <path d="M 114 58 L 126 70 M 126 58 L 114 70"/>
        <path d="M 184 62 L 196 74 M 196 62 L 184 74"/>
        <path d="M 96 104 L 108 116 M 108 104 L 96 116"/>
        <path d="M 156 102 L 168 114 M 168 102 L 156 114"/>
      </g>

      <!-- Offensive O's (Glowing Terracotta Chalk) -->
      <g stroke="#d97757" stroke-width="2.6">
        <circle cx="56" cy="148" r="7.5"/>
        <circle cx="98" cy="154" r="7.5"/>
        <circle cx="122" cy="154" r="7.5"/>
        <circle cx="146" cy="154" r="7.5"/>
        <circle cx="170" cy="154" r="7.5"/>
        <circle cx="204" cy="148" r="7.5"/>
        <!-- QB / RB Backfield -->
        <circle cx="134" cy="186" r="7.5" stroke="#ffc857"/>
        <circle cx="166" cy="192" r="7.0"/>
      </g>

      <!-- Sweeping Glowing Mustard & Terracotta Route Arrows -->
      <!-- Slot Seam / Post Route -->
      <path d="M 204 140 C 204 114, 194 94, 154 78" stroke="#ffc857" stroke-width="2.8" stroke-linecap="round"/>
      <path d="M 164 74 L 152 77 L 159 87" stroke="#ffc857" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
      <!-- Left Go / Corner Route -->
      <path d="M 56 140 L 56 102 L 88 76" stroke="#d97757" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 79 75 L 90 74 L 87 85" stroke="#d97757" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
      <!-- RB Checkdown / Wheel Dashed Route -->
      <path d="M 173 190 C 198 188, 214 176, 218 152" stroke="#f7efe5" stroke-width="2.0" stroke-dasharray="4 4" stroke-linecap="round" opacity="0.8"/>

      <!-- Margin Chalk Notes -->
      <text x="42" y="54" font-family="Space Mono, monospace" font-size="9" font-weight="700" fill="#ffc857" opacity="0.9">W14 · FILM</text>
      <text x="190" y="204" font-family="Space Mono, monospace" font-size="9" font-weight="700" fill="#d97757" opacity="0.95">+4.2 EPA</text>
    </g>

    <!-- Chalk Ledge with Terracotta & Mustard Chalk Sticks -->
    <rect x="40" y="220" width="184" height="8" rx="3" fill="#5c4a3d" stroke="#2d1f14" stroke-width="2.0"/>
    <rect x="64" y="216" width="22" height="5" rx="2" fill="#ffc857"/>
    <rect x="94" y="216" width="18" height="5" rx="2" fill="#d97757"/>
    <rect x="120" y="216" width="16" height="5" rx="2" fill="#f7efe5"/>
  </g>

  <!-- RAZZLE STANDING RELAXED — CALM CHIEF OF STAFF (WARM RIM-LIT) -->
  <g>
    <!-- Swaying Rim-Lit Tail (Clipped Organic Stripes) -->
    <g class="rz-tail" style="transform-box: fill-box; transform-origin: 12% 85%;">
      <path d="M 352 222 C 378 224, 398 206, 402 180 C 405 162, 394 148, 384 156 C 378 162, 386 168, 388 176 C 388 196, 372 210, 348 208 Z" fill="#d97757"/>
      <g clip-path="url(#rz-wr-tail-clip)">
        <path d="M 370 202 L 382 222 L 390 214 L 378 196 Z" fill="#2d1f14"/>
        <path d="M 384 186 L 404 196 L 406 186 L 386 178 Z" fill="#2d1f14"/>
        <circle cx="388" cy="158" r="7.5" fill="#2d1f14"/>
      </g>
      <path d="M 352 222 C 378 224, 398 206, 402 180 C 405 162, 394 148, 384 156 C 378 162, 386 168, 388 176 C 388 196, 372 210, 348 208" stroke="#2d1f14" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
      <!-- Warm mustard rim light along outer tail arc -->
      <path d="M 384 156 C 396 150, 405 164, 401 182 C 398 198, 386 212, 368 219" stroke="#ffc857" stroke-width="2.0" stroke-linecap="round" opacity="0.82"/>
    </g>

    <!-- Relaxed Contrapposto Chief-of-Staff Legs & Plush Paws -->
    <g>
      <path d="M 294 224 C 288 242, 286 256, 288 268 C 290 274, 296 278, 308 278 C 318 278, 321 271, 319 260 L 321 232" fill="#d97757" stroke="#2d1f14" stroke-width="2.8" stroke-linejoin="round"/>
      <path d="M 332 232 L 336 262 C 337 272, 342 278, 354 278 C 365 278, 368 271, 364 261 C 360 250, 358 238, 356 224" fill="#d97757" stroke="#2d1f14" stroke-width="2.8" stroke-linejoin="round"/>
      <!-- Leg stripes -->
      <path d="M 290 244 L 302 246 L 290 251 Z M 360 244 L 348 246 L 361 251 Z" fill="#2d1f14"/>
      <!-- Cream Paw Feet with Subtle Toe Ticks -->
      <path d="M 286 267 C 289 260, 310 260, 316 266 C 319 273, 314 278, 302 278 C 290 278, 284 273, 286 267 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.2"/>
      <path d="M 296 268 L 295 276 M 305 268 L 305 276" stroke="#2d1f14" stroke-width="1.6" stroke-linecap="round"/>
      <path d="M 336 266 C 340 260, 361 260, 366 267 C 368 273, 362 278, 350 278 C 339 278, 334 273, 336 266 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.2"/>
      <path d="M 347 268 L 347 276 M 356 268 L 357 276" stroke="#2d1f14" stroke-width="1.6" stroke-linecap="round"/>
      <!-- Rim light on left leg facing glowing playboard -->
      <path d="M 293 230 C 289 242, 287 254, 288 264" stroke="#ffc857" stroke-width="2.0" stroke-linecap="round" opacity="0.86"/>
    </g>

    <!-- Compact Editorial Torso -->
    <path d="M 290 156 C 304 146, 346 146, 360 158 C 370 176, 370 218, 356 236 C 340 244, 310 244, 294 236 C 282 218, 282 174, 290 156 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.8" stroke-linejoin="round"/>
    <!-- Cream Belly -->
    <path d="M 304 166 C 316 162, 336 162, 346 168 C 354 184, 352 216, 344 232 C 332 238, 316 238, 304 232 C 298 214, 298 184, 304 166 Z" fill="#f7efe5"/>
    <!-- Torso Side Stripes + Warm Rim Accent -->
    <path d="M 288 186 C 296 188, 302 192, 306 196 C 298 197, 292 196, 286 194 Z" fill="#2d1f14"/>
    <path d="M 288 206 C 296 208, 302 211, 306 215 C 298 216, 292 216, 287 214 Z" fill="#2d1f14"/>
    <path d="M 364 186 C 356 188, 350 192, 346 196 C 354 197, 360 196, 366 194 Z" fill="#2d1f14"/>
    <path d="M 364 206 C 356 208, 350 211, 346 215 C 354 216, 360 216, 365 214 Z" fill="#2d1f14"/>
    <!-- Warm Playboard Rim-Lighting Along Left Torso Contour -->
    <path d="M 291 160 C 285 178, 284 212, 294 232" stroke="#ffc857" stroke-width="2.2" stroke-linecap="round" opacity="0.85"/>

    <!-- Left Arm Tucked Casually Holding Film-Room Clipboard -->
    <g>
      <!-- Clipboard under arm -->
      <g transform="rotate(10 370 196)">
        <rect x="358" y="170" width="28" height="44" rx="4" fill="#8a5c3c" stroke="#2d1f14" stroke-width="2.2"/>
        <rect x="362" y="176" width="20" height="32" rx="2" fill="#f7efe5"/>
        <rect x="367" y="168" width="10" height="6" rx="2" fill="#ffc857" stroke="#2d1f14" stroke-width="1.6"/>
        <path d="M 365 184 L 378 184 M 365 190 L 376 190 M 365 196 L 379 196" stroke="#8a7565" stroke-width="1.5" stroke-linecap="round"/>
      </g>
      <!-- Arm curving over clipboard -->
      <path d="M 354 162 C 368 170, 376 192, 368 208 C 364 214, 354 214, 352 206 C 352 198, 356 186, 352 178" fill="#d97757" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
      <ellipse cx="358" cy="208" rx="8.5" ry="7" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.1"/>
    </g>

    <!-- Right Arm Casually Pointing Glowing Mustard Chalk at the Playboard -->
    <g>
      <path d="M 294 164 C 276 168, 260 164, 244 150 C 236 144, 244 132, 254 138 C 266 146, 278 150, 296 150" fill="#d97757" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
      <!-- Warm Rim-Light on Pointing Forearm -->
      <path d="M 252 139 C 266 147, 278 150, 292 150" stroke="#ffc857" stroke-width="2.0" stroke-linecap="round" opacity="0.88"/>
      <path d="M 272 152 L 268 164 M 284 154 L 281 165" stroke="#2d1f14" stroke-width="2.8" stroke-linecap="round"/>
      <!-- Paw + Glowing Mustard Chalk Stick -->
      <ellipse cx="244" cy="144" rx="10" ry="8" transform="rotate(-18 244 144)" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.2"/>
      <path d="M 237 141 L 222 134" stroke="#ffc857" stroke-width="4.2" stroke-linecap="round" filter="url(#rz-wr-chalk-glow)"/>
    </g>

    <!-- Mustard Chief-of-Staff Neckerchief -->
    <path d="M 296 148 C 312 162, 340 162, 354 148 C 354 162, 342 172, 325 172 C 308 172, 296 162, 296 148 Z" fill="#ffc857" stroke="#2d1f14" stroke-width="2.4" stroke-linejoin="round"/>
    <path d="M 320 168 L 314 186 L 326 184 L 330 168 Z" fill="#ffc857" stroke="#2d1f14" stroke-width="2.1" stroke-linejoin="round"/>

    <!-- Razzle's Head (Rim-Lit Ears, Crown, Stripes & Luminous Whiskers!) -->
    <g>
      <!-- Left & Right Ears -->
      <path d="M 296 70 C 287 48, 270 50, 270 67 C 270 78, 278 88, 288 92 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.8" stroke-linejoin="round"/>
      <path d="M 292 71 C 286 59, 278 60, 278 69 C 278 76, 283 81, 288 84 Z" fill="#f0bda8"/>
      <!-- Warm Ear Rim-Light (Left Facing Board) -->
      <path d="M 271 67 C 270 52, 284 48, 294 64" stroke="#ffc857" stroke-width="2.3" stroke-linecap="round"/>

      <path d="M 356 70 C 365 48, 382 50, 382 67 C 382 78, 374 88, 364 92 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.8" stroke-linejoin="round"/>
      <path d="M 360 71 C 366 59, 374 60, 374 69 C 374 76, 369 81, 364 84 Z" fill="#f0bda8"/>
      <!-- Subtle Terracotta Back Rim on Right Ear -->
      <path d="M 381 67 C 382 53, 370 50, 362 61" stroke="#ea9879" stroke-width="1.8" stroke-linecap="round" opacity="0.85"/>

      <!-- Head Base -->
      <path d="M 284 88 C 285 62, 304 54, 326 54 C 348 54, 367 62, 368 88 C 373 96, 382 103, 382 112 C 382 119, 374 123, 368 124 C 371 131, 368 138, 358 142 C 347 146, 338 148, 326 148 C 314 148, 305 146, 294 142 C 284 138, 281 131, 284 124 C 278 123, 270 119, 270 112 C 270 103, 279 96, 284 88 Z" fill="#d97757"/>

      <g clip-path="url(#rz-wr-head-clip)">
        <!-- Warm Left Rim Wash From Playboard Glow -->
        <path d="M 270 54 L 304 54 C 296 86, 294 122, 306 150 L 268 150 Z" fill="#e88c6b" opacity="0.55"/>
        <!-- Cream Cheek Ruffs & Muzzle -->
        <path d="M 270 114 C 282 108, 296 112, 306 117 C 314 111, 338 111, 346 117 C 356 112, 370 108, 382 114 L 384 152 L 268 152 Z" fill="#f7efe5"/>
        <!-- Forehead & Cheek Stripes (with subtle warm rim catch on left stripes) -->
        <path d="M 326 53 C 330 64, 329 73, 326 80 C 323 73, 322 64, 326 53 Z" fill="#2d1f14"/>
        <path d="M 307 57 C 312 65, 315 72, 316 78 C 310 74, 304 68, 302 59 Z" fill="#2d1f14"/>
        <path d="M 305 60 C 308 66, 311 71, 314 75" stroke="#ffc857" stroke-width="1.2" stroke-linecap="round" opacity="0.6"/>
        <path d="M 345 57 C 340 65, 337 72, 336 78 C 342 74, 348 68, 350 59 Z" fill="#2d1f14"/>

        <path d="M 273 101 C 284 102, 292 105, 298 109 C 289 110, 280 109, 270 107 Z" fill="#2d1f14"/>
        <path d="M 274 102 C 283 103, 290 105, 295 108" stroke="#ffc857" stroke-width="1.1" stroke-linecap="round" opacity="0.55"/>
        <path d="M 379 101 C 368 102, 360 105, 354 109 C 363 110, 372 109, 382 107 Z" fill="#2d1f14"/>
        <path d="M 274 122 L 294 121 L 276 128 Z M 378 122 L 358 121 L 376 128 Z" fill="#2d1f14"/>
      </g>

      <!-- Head Outline -->
      <path d="M 284 88 C 285 62, 304 54, 326 54 C 348 54, 367 62, 368 88 C 373 96, 382 103, 382 112 C 382 119, 374 123, 368 124 C 371 131, 368 138, 358 142 C 347 146, 338 148, 326 148 C 314 148, 305 146, 294 142 C 284 138, 281 131, 284 124 C 278 123, 270 119, 270 112 C 270 103, 279 96, 284 88 Z" stroke="#2d1f14" stroke-width="2.8" stroke-linejoin="round"/>

      <!-- Crisp Warm Rim-Light Tracing Head Silhouette (Pops on Deep Espresso!) -->
      <path d="M 285 88 C 286 64, 304 56, 326 56" stroke="#ffc857" stroke-width="2.3" stroke-linecap="round" opacity="0.92"/>
      <path d="M 282 94 C 275 101, 270 106, 271 114 C 272 120, 278 123, 284 125" stroke="#ffc857" stroke-width="2.1" stroke-linecap="round" opacity="0.88"/>
      <path d="M 342 56 C 358 59, 367 68, 368 86" stroke="#d97757" stroke-width="1.8" stroke-linecap="round" opacity="0.75"/>

      <!-- Calm Chief-of-Staff Half-Lidded Eyes -->
      <g class="rz-blink" style="transform-box: fill-box; transform-origin: 50% 50%;">
        <ellipse cx="310" cy="100" rx="10" ry="11.2" fill="#f7efe5"/>
        <g clip-path="url(#rz-wr-eye-l)">
          <ellipse cx="311" cy="103" rx="4.2" ry="4.8" fill="#1a110a"/>
          <circle cx="312.8" cy="101" r="1.5" fill="#ffc857"/>
          <path d="M 298 86 L 322 86 L 322 100.5 C 314 99.8, 306 98.5, 298 97 Z" fill="#d97757"/>
          <path d="M 299 97.5 C 306 99, 314 100, 321 100.5" stroke="#2d1f14" stroke-width="2.8" stroke-linecap="round"/>
        </g>
        <ellipse cx="310" cy="100" rx="10" ry="11.2" stroke="#2d1f14" stroke-width="2.3"/>

        <ellipse cx="340" cy="100" rx="10" ry="11.2" fill="#f7efe5"/>
        <g clip-path="url(#rz-wr-eye-r)">
          <ellipse cx="341" cy="103" rx="4.2" ry="4.8" fill="#1a110a"/>
          <circle cx="342.8" cy="101" r="1.5" fill="#ffc857"/>
          <path d="M 328 86 L 352 86 L 352 96.5 C 344 98.5, 336 99.8, 328 100.5 Z" fill="#d97757"/>
          <path d="M 329 100.5 C 336 99.8, 344 98.5, 351 96.5" stroke="#2d1f14" stroke-width="2.8" stroke-linecap="round"/>
        </g>
        <ellipse cx="340" cy="100" rx="10" ry="11.2" stroke="#2d1f14" stroke-width="2.3"/>
      </g>

      <!-- Nose & Confident Chief-of-Staff Smirk -->
      <path d="M 318.5 116 C 321 113.5, 331 113.5, 333.5 116 C 334.5 118, 329 123, 326 123 C 323 123, 317.5 118, 318.5 116 Z" fill="#b84a39" stroke="#2d1f14" stroke-width="2.0"/>
      <ellipse cx="323.5" cy="116.6" rx="2.4" ry="1.1" fill="#ffc857" opacity="0.85"/>
      <path d="M 326 123 C 325 128, 318 131, 312 128.5 M 326 123 C 327.5 129, 336 131.5, 343 126" stroke="#2d1f14" stroke-width="2.2" stroke-linecap="round"/>

      <!-- Warm Rim-Lit Whiskers (Luminous on #1a110a!) -->
      <path d="M 298 122 C 282 120, 268 122, 254 126" stroke="#ffc857" stroke-width="1.8" stroke-linecap="round" opacity="0.88"/>
      <path d="M 299 128 C 284 129, 272 132, 260 137" stroke="#f0a882" stroke-width="1.7" stroke-linecap="round" opacity="0.82"/>
      <path d="M 354 122 C 370 120, 384 122, 398 126" stroke="#f0a882" stroke-width="1.8" stroke-linecap="round" opacity="0.82"/>
      <path d="M 353 128 C 368 129, 380 132, 392 137" stroke="#d97757" stroke-width="1.7" stroke-linecap="round" opacity="0.78"/>
    </g>
  </g>
</svg>`;
    },

    /* -----------------------------------------------------------------------
       8. footerNapTiger() — viewBox="0 0 300 115"
       Chill Razzle curled up peacefully napping directly along the bottom
       baseline (y=112), head tucked on paws, striped tail draped lazily over
       the edge, tiny animated z z z marks drifting up.
       ----------------------------------------------------------------------- */
    footerNapTiger: function () {
      return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 115" fill="none" role="img" aria-label="Razzle peacefully napping along the footer baseline" class="rz-art rz-art--nap">
  <defs>
    <clipPath id="rz-nap-body-clip">
      <path d="M 96 76 C 118 46, 168 38, 208 48 C 238 56, 255 78, 251 102 C 249 109, 243 112, 233 112 L 106 112 C 98 112, 92 106, 94 96 C 95 86, 94 82, 96 76 Z"/>
    </clipPath>
    <clipPath id="rz-nap-tail-clip">
      <path d="M 244 96 C 264 96, 284 94, 288 82 C 292 71, 282 64, 274 68 C 268 72, 274 78, 274 82 C 272 88, 260 92, 244 88 Z"/>
    </clipPath>
    <clipPath id="rz-nap-head-clip">
      <path d="M 48 74 C 50 52, 70 46, 92 47 C 114 48, 130 58, 132 76 C 136 82, 141 88, 138 96 C 135 104, 122 108, 108 109 C 90 110, 68 109, 54 102 C 44 96, 44 82, 48 74 Z"/>
    </clipPath>
  </defs>

  <!-- Minimal Baseline Shadow (y=112) -->
  <path d="M 28 112 L 268 112" stroke="#c46242" stroke-width="2.0" stroke-linecap="round" opacity="0.5"/>

  <!-- Gently Twitching Striped Tail Draped Lazily Along Right Edge (Clipped Stripes) -->
  <g class="rz-tail" style="transform-box: fill-box; transform-origin: 10% 72%;">
    <path d="M 244 96 C 264 96, 284 94, 288 82 C 292 71, 282 64, 274 68 C 268 72, 274 78, 274 82 C 272 88, 260 92, 244 88 Z" fill="#d97757"/>
    <g clip-path="url(#rz-nap-tail-clip)">
      <path d="M 258 84 L 266 100 L 273 98 L 265 82 Z" fill="#2d1f14"/>
      <path d="M 272 80 L 284 92 L 289 86 L 276 76 Z" fill="#2d1f14"/>
      <circle cx="278" cy="70" r="6.5" fill="#2d1f14"/>
    </g>
    <path d="M 244 96 C 264 96, 284 94, 288 82 C 292 71, 282 64, 274 68 C 268 72, 274 78, 274 82 C 272 88, 260 92, 244 88" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
  </g>

  <!-- Cozy Curled Tiger Loaf Body (Smooth Sloping Shoulder, Flush on y=112) -->
  <g>
    <path d="M 96 76 C 118 46, 168 38, 208 48 C 238 56, 255 78, 251 102 C 249 109, 243 112, 233 112 L 106 112 C 98 112, 92 106, 94 96 C 95 86, 94 82, 96 76 Z" fill="#d97757"/>
    <g clip-path="url(#rz-nap-body-clip)">
      <!-- Sunlit warm back ridge -->
      <path d="M 122 50 C 154 42, 194 44, 224 58 C 194 52, 156 50, 122 58 Z" fill="#ea9879"/>
      <!-- Warm lower shadow along baseline -->
      <path d="M 94 96 C 146 102, 206 102, 254 94 L 256 116 L 90 116 Z" fill="#c46242"/>
      <!-- Lush Bengal Back Stripes Wrapping Over Spine -->
      <path d="M 142 42 C 148 56, 148 72, 142 86 C 134 74, 132 58, 132 44 Z" fill="#2d1f14"/>
      <path d="M 174 40 C 178 56, 176 74, 168 88 C 162 74, 162 56, 164 40 Z" fill="#2d1f14"/>
      <path d="M 206 46 C 208 62, 204 78, 194 90 C 190 76, 192 60, 196 44 Z" fill="#2d1f14"/>
      <path d="M 234 58 C 232 74, 224 86, 214 94 C 214 80, 220 68, 226 54 Z" fill="#2d1f14"/>
    </g>
    <path d="M 96 76 C 118 46, 168 38, 208 48 C 238 56, 255 78, 251 102 C 249 109, 243 112, 233 112 L 106 112 C 98 112, 92 106, 94 96 C 95 86, 94 82, 96 76 Z" stroke="#2d1f14" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
  </g>

  <!-- Subtle Mustard Neckerchief Peek Between Head & Paws -->
  <path d="M 104 94 C 118 100, 134 102, 142 96 L 138 110 L 104 110 Z" fill="#ffc857" stroke="#2d1f14" stroke-width="2.2" stroke-linejoin="round"/>

  <!-- Front Crossed Paws Serving as Soft Pillow (Flush on y=112) -->
  <g>
    <!-- Far paw rounded softly under cheek -->
    <path d="M 33 106 C 34 96, 48 92, 62 96 L 78 102 L 76 112 L 40 112 C 34 112, 32 109, 33 106 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.5" stroke-linejoin="round"/>
    <path d="M 43 102 C 42 106, 42 109, 43 111 M 52 102 C 51 106, 51 109, 52 111" stroke="#2d1f14" stroke-width="1.8" stroke-linecap="round"/>

    <!-- Foreground striped paw & cream toes -->
    <path d="M 96 102 C 102 92, 122 92, 132 100 C 138 105, 136 112, 126 112 L 92 112 C 88 112, 90 106, 96 102 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.5" stroke-linejoin="round"/>
    <path d="M 92 112 C 90 104, 98 98, 110 100 C 118 102, 122 108, 118 112 Z" fill="#f7efe5" stroke="#2d1f14" stroke-width="2.2" stroke-linejoin="round"/>
    <path d="M 102 103 C 101 106, 101 109, 101 111 M 110 104 C 110 107, 110 109, 110 111" stroke="#2d1f14" stroke-width="1.8" stroke-linecap="round"/>
  </g>

  <!-- Tucked Peaceful Sleeping Head -->
  <g>
    <!-- Flattened Sleepy Ears -->
    <path d="M 66 56 C 56 42, 42 46, 44 58 C 46 66, 54 72, 62 72 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.6" stroke-linejoin="round"/>
    <path d="M 62 58 C 56 50, 50 52, 50 58 C 51 62, 55 66, 60 66 Z" fill="#f0bda8"/>

    <path d="M 114 58 C 126 44, 140 48, 138 62 C 136 70, 128 76, 120 76 Z" fill="#d97757" stroke="#2d1f14" stroke-width="2.6" stroke-linejoin="round"/>
    <path d="M 118 60 C 124 52, 130 54, 130 60 C 129 64, 125 68, 120 68 Z" fill="#f0bda8"/>

    <!-- Head Base -->
    <path d="M 48 74 C 50 52, 70 46, 92 47 C 114 48, 130 58, 132 76 C 136 82, 141 88, 138 96 C 135 104, 122 108, 108 109 C 90 110, 68 109, 54 102 C 44 96, 44 82, 48 74 Z" fill="#d97757"/>
    <g clip-path="url(#rz-nap-head-clip)">
      <!-- Cream cheek ruff & squished muzzle -->
      <path d="M 42 84 C 54 78, 68 82, 78 86 C 88 80, 106 82, 118 88 C 128 84, 138 84, 142 90 L 142 114 L 40 114 Z" fill="#f7efe5"/>
      <!-- Forehead & Cheek Stripes -->
      <path d="M 92 46 C 95 54, 94 61, 91 66 C 88 61, 88 54, 92 46 Z" fill="#2d1f14"/>
      <path d="M 76 49 C 80 55, 82 60, 83 64 C 78 61, 74 56, 72 51 Z" fill="#2d1f14"/>
      <path d="M 108 50 C 104 56, 102 61, 101 65 C 106 62, 110 58, 112 52 Z" fill="#2d1f14"/>
      <path d="M 46 78 L 60 81 L 45 84 Z M 134 80 L 118 82 L 135 86 Z" fill="#2d1f14"/>
    </g>
    <path d="M 48 74 C 50 52, 70 46, 92 47 C 114 48, 130 58, 132 76 C 136 82, 141 88, 138 96 C 135 104, 122 108, 108 109 C 90 110, 68 109, 54 102 C 44 96, 44 82, 48 74 Z" stroke="#2d1f14" stroke-width="2.7" stroke-linejoin="round"/>

    <!-- Peacefully Closed Sleeping Eyes (Happy Downward U-Arches) -->
    <path d="M 66 78 C 70 84, 78 84, 82 78" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round"/>
    <path d="M 96 79 C 100 85, 108 85, 112 79" stroke="#2d1f14" stroke-width="2.6" stroke-linecap="round"/>

    <!-- Dusky Rose Nose & Cozy Sleeping Smile -->
    <path d="M 83 89 C 85 87, 92 87, 94 89 C 95 90.5, 91 94.5, 88.5 94.5 C 86 94.5, 82 90.5, 83 89 Z" fill="#b84a39" stroke="#2d1f14" stroke-width="1.8"/>
    <path d="M 88.5 94.5 C 88 98, 83 100, 78 98.5 M 88.5 94.5 C 90 98.5, 96 100, 101 97.5" stroke="#2d1f14" stroke-width="2.0" stroke-linecap="round"/>

    <!-- Relaxed Drooping Whiskers -->
    <path d="M 62 93 C 48 93, 38 96, 28 100 M 63 98 C 50 100, 40 104, 32 108" stroke="#3b281c" stroke-width="1.5" stroke-linecap="round"/>
    <path d="M 114 94 C 126 95, 136 97, 144 101" stroke="#3b281c" stroke-width="1.5" stroke-linecap="round"/>
  </g>

  <!-- Animated Floating "z z z" Sleep Marks (Terracotta/Mustard with Ink Stroke: Crisp on Sand & Espresso!) -->
  <g>
    <!-- Small z -->
    <g class="rz-zzz" style="animation-delay: 0s;">
      <path d="M 114 40 L 122 40 L 114 48 L 122 48" stroke="#2d1f14" stroke-width="4.2" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 114 40 L 122 40 L 114 48 L 122 48" stroke="#ffc857" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round"/>
    </g>
    <!-- Medium z -->
    <g class="rz-zzz" style="animation-delay: 0.85s;">
      <path d="M 130 25 L 141 25 L 130 36 L 141 36" stroke="#2d1f14" stroke-width="4.6" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 130 25 L 141 25 L 130 36 L 141 36" stroke="#d97757" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
    </g>
    <!-- Larger z -->
    <g class="rz-zzz" style="animation-delay: 1.7s;">
      <path d="M 150 10 L 164 10 L 150 24 L 164 24" stroke="#2d1f14" stroke-width="5.0" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M 150 10 L 164 10 L 150 24 L 164 24" stroke="#ffc857" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
    </g>
  </g>
</svg>`;
    }
  };

  root.RazzleArt = RazzleArt;
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = RazzleArt;
  }
})(typeof window !== 'undefined' ? window : globalThis);
