from nexus_causal import make
env = make("counterfactual-8m", seed=999)
obs = env.reset()
obs, events, dag = env.step({"co2_ppm": 800})
print(obs, events, dag[-1] if dag else None)
