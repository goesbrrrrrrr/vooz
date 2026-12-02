"""ЛР 2: четырёхканальная СМО с отказами, вариант 26."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from common import *
from math import factorial

OUT=Path(__file__).resolve().parent

def main():
    lam,mu,n,dt,L=2.57,4.01,4,1,15
    alpha=lam/mu; q=generator([lam]*n,[i*mu for i in range(1,n+1)])
    weights=np.array([alpha**k/factorial(k) for k in range(n+1)]); p=weights/weights.sum(); assert np.allclose(p,stationary(q))
    h=.05; initial=[1,0,0,0,0]; t,history=rk4(q,initial,h,int(L*dt/h)); check_history(history)
    indices=np.arange(0,len(t),round(dt/h)); sampled=history[indices]
    _,bad=rk4(q,initial,dt,1)
    rows=[[i,float(t[j]),*history[j],float(history[j].sum())] for i,j in enumerate(indices)]
    csv_table(OUT/'stationary.csv',['k','p'],list(enumerate(p))); csv_table(OUT/'rk4.csv',['i','t','p0','p1','p2','p3','p4','S'],rows)
    plot_probs(OUT/'probabilities.png',t,history)
    plot_graph(OUT/'states.png',q,linear=True)
    r=Report(2,'Система массового обслуживания с отказами','26')
    r.h('Цель и исходные данные'); r.p('Найти стационарные и нестационарные вероятности четырёхканальной СМО, вероятность отказа и относительную пропускную способность.'); r.eq('n = 4; λ = 2,57; μ = 4,01; Δt = 1; L = 15.')
    r.h('1. Стационарные вероятности'); r.p('Состояние Sₖ соответствует k занятым каналам. При k < 4 поступление заявки переводит систему в Sₖ₊₁ с интенсивностью λ. Из Sₖ обслуживание завершается с суммарной интенсивностью kμ.')
    r.image(OUT/'states.png','Рисунок 1 — Граф состояний СМО')
    r.eq('α = λ/μ;    p₀ = 1/Σ(αᵏ/k!);    pₖ = (αᵏ/k!)p₀.')
    r.table(['k','αᵏ/k!','pₖ'],[[k,weights[k],p[k]] for k in range(n+1)],8)
    r.p(f'α = {fmt(alpha,8)}; S = {fmt(p.sum(),10)}. Вероятности также проверены решением линейной системы Qᵀp = 0 с условием нормировки.')
    r.h('2. Уравнения и метод Рунге — Кутты'); r.eq('p′₀ = −λp₀ + μp₁;')
    r.eq('p′ₖ = λpₖ₋₁ − (λ+kμ)pₖ + (k+1)μpₖ₊₁,  k=1,2,3;')
    r.eq('p′₄ = λp₃ − 4μp₄;    p(0) = (1,0,0,0,0).')
    r.p('Для функции f(p) = Qᵀp применяем классический метод четвёртого порядка:'); r.eq('k₁ = f(p);  k₂ = f(p+hk₁/2);  k₃ = f(p+hk₂/2);  k₄ = f(p+hk₃);'); r.eq('p(t+h) = p(t) + h(k₁+2k₂+2k₃+k₄)/6.')
    r.p(f'Проверка шага Δt=1 показывает неустойчивость: после первого шага p₀ = {fmt(bad[-1,0],4)}, p₁ = {fmt(bad[-1,1],4)}. Это не вероятности. Поэтому для вычислений выбран внутренний шаг h=0,05, а вывод сохранён с заданным интервалом Δt=1 (20 внутренних шагов на строку).')
    r.table(['i','t','p₀','p₁','p₂','p₃','p₄','S'],rows,6)
    r.p(f'Максимальная погрешность нормировки по всем внутренним шагам: {np.max(abs(history.sum(axis=1)-1)):.2e}. Максимальное отклонение от стационарного вектора при t=15: {np.max(abs(sampled[-1]-p)):.2e}.')
    r.h('3. Характеристики системы'); r.eq('Pотк = p₄;     q = 1 − p₄.')
    r.p(f'Pотк = {fmt(p[-1],8)} ({fmt(p[-1]*100,4)} %); q = {fmt(1-p[-1],8)}. Абсолютная пропускная способность A = λq = {fmt(lam*(1-p[-1]),6)} заявки за единицу времени.')
    r.h('4. Графики вероятностей'); r.image(OUT/'probabilities.png','Рисунок 2 — Динамика вероятностей состояний')
    r.h('Вывод'); r.p('Вероятности при малом устойчивом шаге интегрирования сходятся к рассчитанным по формулам Эрланга значениям. Система обслуживает почти все заявки; отказ происходит только при занятости всех четырёх каналов.')
    r.finish(OUT/'Lab02.docx','Лабораторная работа 2 (ТМО).pdf, вариант 26, формулы (3), (7)–(9).')

if __name__=='__main__': main()
