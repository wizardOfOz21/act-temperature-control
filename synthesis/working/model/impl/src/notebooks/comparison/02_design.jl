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

# Пакеты требуют другую версию ForwardDiff, чем системный образ Engee.
# Julia запускается с собственным проектом, без изменения окружения Engee.
bo_program = raw"""
import Pkg
withenv("JULIA_PKG_PRECOMPILE_AUTO"=>"0") do
    Pkg.add([Pkg.PackageSpec(name="BayesianOptimization",version="0.2.5"),
             Pkg.PackageSpec(name="GaussianProcesses",version="0.12.5")]; io=devnull)
end
using BayesianOptimization, GaussianProcesses, Random, LinearAlgebra
BLAS.set_num_threads(1)
Random.seed!(2026)
C,G,b,U,Ta,r,h,stop,N = parse.(Float64, ARGS)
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

# Нижняя граница времени входа в полосу при максимальной команде.
function earliest()
    T,P = Ta,0.0
    for n in 0:round(Int,stop/h)
        T >= r-0.05*(r-Ta) && return n
        T += h*(P-G*(T-Ta))/C
        P += h*(U-P)/b
    end
    error("За горизонт расчёта камера не успевает прогреться")
end
const n0 = earliest()
const history = NTuple{6,Float64}[]
function evaluate_pid(x)
    gains = (50+350*x[1], 0.1+0.9*x[2], 800*x[3])
    ts,over = estimate(gains,C,G,b,U,Ta,r,h,stop,N)
    n = isfinite(ts) ? round(Int,ts/h) : round(Int,stop/h)+1
    @assert n >= n0
    loss = log1p(n-n0+over/(1+over))
    push!(history,(gains...,ts,over,loss))
    return loss
end
gp = ElasticGPE(3; mean=MeanConst(-2.0), kernel=SEArd(log.([0.35,0.25,0.35]),log(2.0)),
                logNoise=log(0.001), capacity=64)
opt = BOpt(evaluate_pid,gp,ExpectedImprovement(),NoModelOptimizer(),zeros(3),ones(3);
           sense=BayesianOptimization.Min, initializer_iterations=8, maxiterations=40,
           acquisitionoptions=(method=:LD_LBFGS,restarts=12,maxeval=200,maxtime=Inf),
           verbosity=BayesianOptimization.Silent)
result = boptimize!(opt)
@assert length(history)==40 && minimum(last,history)==result.observed_optimum
for row in history
    println("PIDROW ",join(row,","))
end
"""
function tune_pid()
    env = joinpath(homedir(),".act-pid-bo")
    jl = joinpath(Sys.BINDIR,"julia")
    args = string.([C,G,τ_exe,P_max,T_amb,T_nom,h,horizon,Nfilter])
    cmd = `$jl --startup-file=no --project=$env -e $bo_program $args`
    lines = readlines(addenv(cmd,"JULIA_NUM_PRECOMPILE_TASKS"=>"2"))
    rows = [Tuple(parse.(Float64,split(line[8:end],","))) for line in lines if startswith(line,"PIDROW ")]
    @assert length(rows)==40
    return rows
end
trials = tune_pid()
best_step = argmin(last.(trials))
best_unrestricted = trials[best_step][1:3]
# Среди проверенных троек отдельно выбираем полный ПИД, как и при ручном подборе.
pid_steps = findall(row->row[3]>0, trials)
pid_step = pid_steps[argmin(last.(trials[pid_steps]))]
automatic = trials[pid_step][1:3]
println("Циглер — Никольс: ",zn)
println("Лучшая проверенная тройка на шаге ",best_step,": ",trials[best_step])
println("Полный ПИД на шаге ",pid_step,": ",trials[pid_step])
