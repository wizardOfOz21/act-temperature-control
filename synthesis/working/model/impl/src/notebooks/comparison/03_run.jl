# Контрольные запуски в Engee. Не перезаписываем файл модели.
function experiment(gains,stop)
    kp,ki,kd = gains
    engee.set_param!(model_name*"/PID-controller","P"=>Float64(kp),"I"=>Float64(ki),
                    "D"=>Float64(kd),"N"=>Nfilter)
    engee.set_param!(model_name,"StopTime"=>Int(stop))
    result = engee.run(model_name;verbose=false)
    data = collect(result["T(t)"])
    t,y = data.time,data.value
    @assert abs(first(t))<1e-7 && abs(last(t)-stop)<1e-5
    @assert abs(first(y)-T_0)<1e-6 && all(isfinite,y)
    out = findlast(x->abs(x-T_nom)>0.05*(T_nom-T_0),y)
    ts = isnothing(out) ? 0.0 : out==length(y) ? Inf : t[out+1]
    over = 100*max(0.0,maximum(y)-T_nom)/(T_nom-T_0)
    return (t=t,y=y,ts=ts,over=over)
end
cases = ["p"=>(80.,0.,0.),"pi"=>(80.,0.8,0.),"pi2"=>(80.,0.4,0.),
         "manual"=>(80.,0.4,50.),"zn"=>zn,"adjusted"=>(zn[1],0.5,zn[3]),"auto"=>automatic,
         "unrestricted"=>best_unrestricted]
function compare_runs(cases)
    runs = Dict()
    for (name,gains) in cases
        a = experiment(gains,horizon)
        runs[name] = a
        println(name," ",round.([a.ts,a.over,maximum(a.y),last(a.y)],digits=5))
        flush(stdout)
    end
    return runs
end
runs = compare_runs(cases)

# Дополнительные проверки и экспорт записей по запросу.
function verify_horizon()
    for (name,gains) in cases[[4,6,7,8]]
        extended = experiment(gains,2*horizon)
        base = runs[name]
        println(name," ",extended.ts," ",extended.over," ",extended.y[end])
        @assert isapprox(extended.ts,base.ts) && isapprox(extended.over,base.over)
    end
end

function export_pid(folder)
    mkpath(folder)
    open(joinpath(folder,"trials.csv"),"w") do io
        println(io,"kp,ki,kd,ts,overshoot,loss")
        for row in trials
            println(io,join(row,","))
        end
    end
    names = first.(cases)
    t = runs["auto"].t
    @assert all(name->runs[name].t==t,names)
    open(joinpath(folder,"engee.csv"),"w") do io
        println(io,"time,",join(names,","))
        for i in eachindex(t)
            println(io,t[i],",",join((runs[name].y[i] for name in names),","))
        end
    end
end
