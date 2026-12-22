# Рабочий каталог — impl/build. В чистом сеансе откроем модель.
using DataFrames
C, G, τ_exe, P_max = 1000.0, 10.0, 5.0, 1000.0
T_amb, T_nom, T_0, P_0 = 20.0, 60.0, 20.0, 0.0
model_name = "pid_manual_tuning"
engee.open(model_name * ".engee")
