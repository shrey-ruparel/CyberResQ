/* CyberResQ global FX: scroll progress, cursor spotlight, click ripples. */
(function () {
    'use strict';
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    document.addEventListener('DOMContentLoaded', () => {
        // Scroll progress
        const bar = document.createElement('div');
        bar.id = 'fxProgress';
        document.body.appendChild(bar);
        let ticking = false;
        const update = () => {
            const max = document.documentElement.scrollHeight - innerHeight;
            bar.style.transform = `scaleX(${max > 0 ? scrollY / max : 0})`;
            ticking = false;
        };
        addEventListener('scroll', () => {
            if (!ticking) { ticking = true; requestAnimationFrame(update); }
        }, { passive: true });
        update();

        if (reduced) return;

        // Cursor spotlight, only for real mouse pointers
        if (window.matchMedia('(pointer: fine)').matches) {
            const spot = document.createElement('div');
            spot.id = 'fxSpot';
            document.body.appendChild(spot);
            let x = innerWidth / 2, y = innerHeight / 2, tx = x, ty = y, running = false;
            const follow = () => {
                x += (tx - x) * 0.15;
                y += (ty - y) * 0.15;
                spot.style.transform = `translate3d(${x}px, ${y}px, 0)`;
                running = Math.abs(tx - x) > 0.5 || Math.abs(ty - y) > 0.5;
                if (running) requestAnimationFrame(follow);
            };
            addEventListener('pointermove', e => {
                if (e.pointerType !== 'mouse') return;
                tx = e.clientX; ty = e.clientY;
                document.body.classList.add('fx-pointer');
                if (!running) { running = true; requestAnimationFrame(follow); }
            }, { passive: true });
            document.addEventListener('mouseleave', () => document.body.classList.remove('fx-pointer'));
        }

        // Click ripple on buttons and links
        document.addEventListener('pointerdown', e => {
            if (!e.target.closest('a, button, .btn')) return;
            const r = document.createElement('span');
            r.className = 'fx-ripple';
            r.style.left = `${e.clientX}px`;
            r.style.top = `${e.clientY}px`;
            document.body.appendChild(r);
            setTimeout(() => r.remove(), 650);
        });
    });
})();
