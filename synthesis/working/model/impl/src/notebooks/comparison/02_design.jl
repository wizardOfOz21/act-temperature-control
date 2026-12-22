# Исходные данные из первой ячейки. Шаг совпадает с настройкой решателя Engee.
h, horizon, Nfilter = 0.01, 600.0, 4.0
# По касательной к отклику на ступень мощности P_max при разомкнутом контуре.
function reaction(C,G,b,U)
    a = C/G
    ti = a*b*log(a/b)/(a-b)
    rise = U/G*(1-(a*exp(-ti/a)-b*exp(-ti/b))/(a-b))
    m = U/G*(exp(-ti/a)-exp(-ti/b))/(a-b)
    L = ti-rise/m
    kp = 1.2*U/(m*L)
    return (kp,kp/(2*L),kp*L/2)
end
zn = reaction(C,G,τ_exe,P_max)

# Вспомогательный расчёт по (10). Все производные берутся в начале шага.
function estimate(gains,C,G,b,U,Ta,r,h,stop,N)
    kp,ki,kd = gains
    T,P,I,z = Ta,0.0,0.0,0.0
    peak,last = T,-1
    count = round(Int,stop/h)
    for k in 0:count
        peak = max(peak,T)
        e = r-T
        abs(e)>0.05*(r-Ta) && (last=k)
        dz = N*(e-z)
        v = clamp(kp*e+ki*I+kd*dz,0.0,U)
        T += h*(P-G*(T-Ta))/C
        P += h*(v-P)/b
        I += h*e
        z += h*dz
    end
    return (last==count ? Inf : (last+1)*h, 100*max(0.0,peak-r)/(r-Ta))
end
function train_and_select()
    # В координатах, делённых на шаги сетки, у каждого центра восемь
    # равноудалённых ближайших соседей — вершины соответствующей ячейки.
    q = [estimate((50*p,i/10,100*d),C,G,τ_exe,P_max,T_amb,T_nom,h,horizon,Nfilter)
         for p in 1:8, i in 1:10, d in 0:8]
    best = (Inf,Inf)
    choice = (0.0,0.0,0.0)
    for p in 1:7, i in 1:9, d in 1:8
        near = @view q[p:p+1,i:i+1,d:d+1]
        all(x->isfinite(x[1]),near) || continue
        pred = (sum(x->round(Int,x[1]/h),near)*h/8,sum(last,near)/8)
        if pred < best
            best,choice = pred,(50.0*p+25,(i+0.5)/10,100.0*d-50)
        end
    end
    @assert isfinite(best[1])
    return choice,best
end
automatic, prediction = train_and_select()
println("ZN = ",zn,"  kNN = ",automatic,"  прогноз = ",prediction)
