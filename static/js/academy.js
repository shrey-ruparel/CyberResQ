/* CyberResQ Academy: progress, quizzes, ranks and certificate.
 * Progress lives in localStorage, so learners need no account. */
(function () {
    'use strict';

    const STORE_KEY = 'cyberresq-academy-v1';

    function load() {
        try {
            const data = JSON.parse(localStorage.getItem(STORE_KEY));
            if (data && typeof data === 'object' && data.modules) return data;
        } catch (e) { /* corrupted or blocked storage: start fresh */ }
        return { modules: {}, name: '' };
    }

    function save(state) {
        try { localStorage.setItem(STORE_KEY, JSON.stringify(state)); } catch (e) { /* storage full or blocked */ }
    }

    function moduleState(state, slug) {
        if (!state.modules[slug]) state.modules[slug] = { best: 0, passed: false, lessonsSeen: 0 };
        return state.modules[slug];
    }

    function readJSON(id) {
        const el = document.getElementById(id);
        return el ? JSON.parse(el.textContent) : null;
    }

    function escapeHTML(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    /* ─── Effects ─── */
    function tilt(cards) {
        if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
        cards.forEach(card => {
            card.addEventListener('pointermove', e => {
                const r = card.getBoundingClientRect();
                const x = (e.clientX - r.left) / r.width;
                const y = (e.clientY - r.top) / r.height;
                card.style.transform = `perspective(900px) rotateX(${(0.5 - y) * 10}deg) rotateY(${(x - 0.5) * 12}deg) translateY(-4px)`;
                card.style.setProperty('--mx', `${x * 100}%`);
                card.style.setProperty('--my', `${y * 100}%`);
            });
            card.addEventListener('pointerleave', () => { card.style.transform = ''; });
        });
    }

    function typeLines(el, lines) {
        if (!el) return;
        let line = 0, char = 0;
        const out = el.querySelector('.out');
        function step() {
            const text = lines[line];
            out.textContent = text.slice(0, ++char);
            if (char < text.length) return setTimeout(step, 28 + Math.random() * 40);
            setTimeout(() => {
                line = (line + 1) % lines.length;
                char = 0;
                step();
            }, 2200);
        }
        step();
    }

    function confetti() {
        if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
        const canvas = document.createElement('canvas');
        canvas.id = 'acConfetti';
        document.body.appendChild(canvas);
        const ctx = canvas.getContext('2d');
        canvas.width = innerWidth;
        canvas.height = innerHeight;
        const colors = ['#68ccd9', '#f9b75c', '#a78bfa', '#10b981', '#ef4444'];
        const bits = Array.from({ length: 160 }, () => ({
            x: innerWidth / 2 + (Math.random() - 0.5) * 200,
            y: innerHeight / 2,
            vx: (Math.random() - 0.5) * 16,
            vy: -Math.random() * 16 - 4,
            s: 4 + Math.random() * 6,
            r: Math.random() * Math.PI,
            c: colors[(Math.random() * colors.length) | 0],
        }));
        let frame = 0;
        (function draw() {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            bits.forEach(b => {
                b.vy += 0.45; b.x += b.vx; b.y += b.vy; b.r += 0.15;
                ctx.save();
                ctx.translate(b.x, b.y);
                ctx.rotate(b.r);
                ctx.fillStyle = b.c;
                ctx.fillRect(-b.s / 2, -b.s / 4, b.s, b.s / 2);
                ctx.restore();
            });
            if (++frame < 160) requestAnimationFrame(draw);
            else canvas.remove();
        })();
    }

    /* ─── Hub page ─── */
    function initHub() {
        const meta = readJSON('acHubData');
        const state = load();
        let xp = 0, done = 0;

        meta.modules.forEach(m => {
            const s = state.modules[m.slug];
            const card = document.querySelector(`.ac-card[data-slug="${m.slug}"]`);
            if (!card) return;
            const bar = card.querySelector('.ac-progress i');
            const status = card.querySelector('.ac-status');
            if (s && s.passed) {
                xp += m.xp;
                done += 1;
                card.classList.add('is-done');
                bar.style.width = '100%';
                status.textContent = `Completed · best score ${s.best}%`;
            } else if (s && (s.lessonsSeen > 0 || s.best > 0)) {
                const pct = Math.round((Math.min(s.lessonsSeen, m.lessons) / (m.lessons + 1)) * 100);
                bar.style.width = `${Math.max(pct, 8)}%`;
                status.textContent = s.best > 0 ? `Best score ${s.best}% · pass at ${meta.pass}%` : 'In progress';
            }
        });

        // XP ring
        const ring = document.querySelector('.ac-ring .bar');
        if (ring) {
            const c = 2 * Math.PI * ring.r.baseVal.value;
            ring.style.strokeDasharray = c;
            ring.style.strokeDashoffset = c;
            requestAnimationFrame(() => {
                ring.style.strokeDashoffset = c * (1 - xp / meta.totalXp);
            });
        }
        const counter = document.getElementById('acXp');
        if (counter) {
            const start = performance.now();
            (function tick(now) {
                const t = Math.min((now - start) / 1200, 1);
                counter.textContent = Math.round(xp * (1 - Math.pow(1 - t, 3)));
                if (t < 1) requestAnimationFrame(tick);
            })(start);
        }

        // Rank
        let rankIndex = 0;
        meta.ranks.forEach((r, i) => { if (xp >= r.min_xp) rankIndex = i; });
        const rank = meta.ranks[rankIndex];
        const next = meta.ranks[rankIndex + 1];
        document.getElementById('acRankTitle').textContent = rank.title;
        document.getElementById('acRankNext').textContent = next
            ? `${next.min_xp - xp} XP to ${next.title}`
            : 'Maximum rank reached. Claim your certificate!';
        document.querySelectorAll('.ac-ladder div').forEach((d, i) => d.classList.toggle('on', i <= rankIndex));
        const doneEl = document.getElementById('acDone');
        if (doneEl) doneEl.textContent = `${done}/${meta.modules.length}`;

        // Continue button: first module not yet passed
        const nextModule = meta.modules.find(m => !(state.modules[m.slug] || {}).passed);
        const cont = document.getElementById('acContinue');
        if (cont) {
            if (nextModule) {
                cont.href = nextModule.url;
                cont.querySelector('span').textContent = done ? 'Continue training' : 'Start training';
            } else {
                cont.href = '#acCertSection';
                cont.querySelector('span').textContent = 'Get your certificate';
            }
        }

        // Certificate
        const allDone = done === meta.modules.length;
        document.getElementById('acCertLocked').hidden = allDone;
        document.getElementById('acCertForm').hidden = !allDone;
        const nameInput = document.getElementById('acCertName');
        const certificate = document.getElementById('acCertificate');
        if (allDone) {
            nameInput.value = state.name || '';
            const avg = Math.round(meta.modules.reduce((sum, m) => sum + state.modules[m.slug].best, 0) / meta.modules.length);
            document.getElementById('acCertScore').textContent = `${avg}%`;
            document.getElementById('acCertDate').textContent = new Date().toLocaleDateString('en-IN', { day: 'numeric', month: 'long', year: 'numeric' });
        }
        document.getElementById('acCertGenerate').addEventListener('click', () => {
            const name = nameInput.value.trim();
            if (!name) { nameInput.focus(); return; }
            state.name = name.slice(0, 60);
            save(state);
            document.getElementById('acCertNameOut').textContent = state.name;
            certificate.hidden = false;
            document.getElementById('acCertPrint').hidden = false;
            certificate.scrollIntoView({ behavior: 'smooth', block: 'center' });
            confetti();
        });
        document.getElementById('acCertPrint').addEventListener('click', () => window.print());

        document.getElementById('acReset').addEventListener('click', () => {
            if (confirm('Reset all Academy progress on this device?')) {
                localStorage.removeItem(STORE_KEY);
                location.reload();
            }
        });

        tilt(document.querySelectorAll('.ac-card'));
        typeLines(document.querySelector('.ac-terminal'), [
            'scan --threats india --year 2025',
            'learn --module "UPI fraud" --mode interactive',
            'verify --link "sbi.co.in.kyc-update.top"  # phish detected',
            'rank --current  # train to become a Cyber Guardian',
        ]);
    }

    /* ─── Module page ─── */
    function initModule() {
        const data = readJSON('acModuleData');
        const state = load();
        const ms = moduleState(state, data.slug);
        const steps = Array.from(document.querySelectorAll('.ac-step'));
        const panes = Array.from(document.querySelectorAll('.ac-pane'));
        const quizIndex = panes.length - 1;
        let current = 0;

        function show(i, scroll = true) {
            current = i;
            panes.forEach((p, n) => p.classList.toggle('active', n === i));
            steps.forEach((s, n) => {
                s.classList.toggle('active', n === i);
                s.classList.toggle('seen', n < Math.max(ms.lessonsSeen, i));
                s.disabled = n > Math.max(ms.lessonsSeen, i) && n !== quizIndex;
            });
            if (i < quizIndex && i + 1 > ms.lessonsSeen) {
                ms.lessonsSeen = i + 1;
                save(state);
            }
            if (i === quizIndex) startQuiz();
            if (scroll) window.scrollTo({ top: document.querySelector('.ac-steps').getBoundingClientRect().top + scrollY - 110, behavior: 'smooth' });
        }

        steps.forEach((s, i) => s.addEventListener('click', () => { if (!s.disabled) show(i); }));
        document.querySelectorAll('[data-go]').forEach(btn => {
            btn.addEventListener('click', () => show(current + Number(btn.dataset.go)));
        });

        /* Quiz engine */
        const quizEl = document.getElementById('acQuiz');
        let qi = 0, correct = 0;

        function startQuiz() {
            qi = 0;
            correct = 0;
            renderQuestion();
        }

        function renderQuestion() {
            const q = data.quiz[qi];
            const keys = ['A', 'B', 'C', 'D'];
            quizEl.innerHTML = `
                <div class="ac-q-head"><span>Question ${qi + 1} of ${data.quiz.length}</span><span>${correct} correct</span></div>
                <div class="ac-q-bar"><i style="width:${(qi / data.quiz.length) * 100}%"></i></div>
                <div class="ac-q">${escapeHTML(q.q)}</div>
                <div class="ac-options">
                    ${q.options.map((o, n) => `<button type="button" class="ac-opt" data-n="${n}"><span class="key">${keys[n]}</span><span>${escapeHTML(o)}</span></button>`).join('')}
                </div>
                <div class="ac-explain" id="acExplain"></div>
                <div class="ac-nav"><span></span><button type="button" class="ac-btn" id="acNextQ" hidden><span>${qi + 1 < data.quiz.length ? 'Next question' : 'See results'}</span><i class="fas fa-arrow-right"></i></button></div>`;
            quizEl.querySelectorAll('.ac-opt').forEach(btn => btn.addEventListener('click', () => answer(Number(btn.dataset.n))));
            quizEl.querySelector('#acNextQ').addEventListener('click', () => {
                qi += 1;
                if (qi < data.quiz.length) renderQuestion(); else results();
            });
        }

        function answer(n) {
            const q = data.quiz[qi];
            const opts = quizEl.querySelectorAll('.ac-opt');
            opts.forEach(o => { o.disabled = true; });
            opts[q.answer].classList.add('correct');
            const right = n === q.answer;
            if (right) correct += 1; else opts[n].classList.add('wrong');
            const ex = quizEl.querySelector('#acExplain');
            ex.innerHTML = `<strong>${right ? '✅ Correct.' : '❌ Not quite.'}</strong> ${escapeHTML(q.explain)}`;
            ex.classList.add('show');
            quizEl.querySelector('#acNextQ').hidden = false;
            quizEl.querySelector('.ac-q-head span:last-child').textContent = `${correct} correct`;
        }

        // Keyboard: 1-4 / A-D to answer, Enter for next
        document.addEventListener('keydown', e => {
            if (current !== quizIndex) return;
            const map = { '1': 0, '2': 1, '3': 2, '4': 3, a: 0, b: 1, c: 2, d: 3 };
            const n = map[e.key.toLowerCase()];
            const opts = quizEl.querySelectorAll('.ac-opt:not(:disabled)');
            if (n !== undefined && opts.length && opts[n]) opts[n].click();
            const next = quizEl.querySelector('#acNextQ:not([hidden]), #acRetry');
            if (e.key === 'Enter' && next) next.click();
        });

        function results() {
            const pct = Math.round((correct / data.quiz.length) * 100);
            const passed = pct >= data.pass;
            const firstPass = passed && !ms.passed;
            ms.best = Math.max(ms.best, pct);
            ms.passed = ms.passed || passed;
            ms.lessonsSeen = Math.max(ms.lessonsSeen, data.lessonCount);
            save(state);
            quizEl.innerHTML = `
                <div class="ac-result">
                    <div class="score">${pct}%</div>
                    <div class="verdict ${passed ? 'pass' : 'fail'}">${passed ? 'Module cleared' : 'Almost there'}</div>
                    <p class="text-secondary mt-3 mb-4">${correct} of ${data.quiz.length} correct · ${passed
                        ? (firstPass ? `+${data.xp} XP earned` : 'XP already earned for this module')
                        : `You need ${data.pass}% to clear this module. Review the lessons and try again.`}</p>
                    <div class="d-flex flex-wrap gap-3 justify-content-center">
                        <button type="button" class="ac-btn ghost" id="acRetry"><i class="fas fa-rotate-right"></i><span>Retry quiz</span></button>
                        ${data.nextUrl ? `<a class="ac-btn" href="${data.nextUrl}"><span>Next module</span><i class="fas fa-arrow-right"></i></a>` : ''}
                        <a class="ac-btn ${data.nextUrl ? 'ghost' : ''}" href="${data.hubUrl}"><i class="fas fa-grip"></i><span>All modules</span></a>
                    </div>
                </div>`;
            quizEl.querySelector('#acRetry').addEventListener('click', startQuiz);
            if (passed) confetti();
        }

        show(0, false);
    }

    document.addEventListener('DOMContentLoaded', () => {
        if (document.getElementById('acHubData')) initHub();
        if (document.getElementById('acModuleData')) initModule();
    });
})();
