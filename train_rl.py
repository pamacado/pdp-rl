# train_rl.py
# Training script for Pixel Defenders Puzzle agent using PPO (or MaskablePPO)

import sys
import os
import argparse
import numpy as np
from stable_baselines3.common.callbacks import BaseCallback

sys.path.insert(0, os.path.dirname(__file__))

class ScoreLoggingCallback(BaseCallback):
    def __init__(self, verbose=0):
        super().__init__(verbose)
        self.scores = []

    def _on_step(self) -> bool:
        for info in self.locals.get("infos", []):
            if "final_score" in info:
                self.scores.append(info["final_score"])
        return True

    def _on_rollout_end(self) -> None:
        if self.scores:
            self.logger.record("rollout/real_score_mean", np.mean(self.scores))
            self.logger.record("rollout/real_score_max", np.max(self.scores))
            self.scores = self.scores[-100:]

def make_env(rank, seed=0, core_only=False):
    """Create environment factory for SB3 multiprocessing."""
    def _init():
        from pixel_defenders_env import PixelDefendersEnv
        from stable_baselines3.common.monitor import Monitor
        from sb3_contrib.common.wrappers import ActionMasker
        
        env = PixelDefendersEnv(core_gameplay_only=core_only)
        env = Monitor(env)
        env = ActionMasker(env, lambda env: env.get_wrapper_attr("action_masks")())
        env.reset(seed=seed + rank)
        return env
    return _init

def train_maskable_ppo(timesteps, save_name, tb_log, load_path=None, n_envs=1, verbose=1, core_only=False):
    """Train using MaskablePPO from sb3-contrib (respects action masks)."""
    from sb3_contrib import MaskablePPO
    from stable_baselines3.common.vec_env import SubprocVecEnv, DummyVecEnv
    from stable_baselines3.common.utils import set_random_seed
    
    set_random_seed(42)
    
    print(f"Initializing {n_envs} parallel environments (core_only={core_only})...")
    if n_envs > 1:
        env = SubprocVecEnv([make_env(i, core_only=core_only) for i in range(n_envs)])
    else:
        env = DummyVecEnv([make_env(0, core_only=core_only)])
    
    print(f"Training MaskablePPO for {timesteps:,} timesteps...")
    print(f"Observation space: {env.observation_space}")
    print(f"Action space: {env.action_space}")
    print(f"Verbose level: {verbose} (set to 0 for maximum speed/silent)")
    
    if load_path and os.path.exists(load_path):
        print(f"Loading pretrained model from {load_path}...")
        custom_objects = {
            "learning_rate": 1e-5,
            "clip_range": 0.05,
            "n_epochs": 10,
            "batch_size": 256,
            "gamma": 0.995,
            "gae_lambda": 0.98,
            "ent_coef": 0.0
        }
        model = MaskablePPO.load(load_path, env=env, custom_objects=custom_objects)
    elif load_path:
        print(f"[!] Warning: Load path '{load_path}' does not exist. Starting training from scratch.")
        model = MaskablePPO(
            "MlpPolicy",
            env,
            policy_kwargs=dict(net_arch=[512, 512]),
            verbose=verbose,
            tensorboard_log=tb_log,
            learning_rate=2e-4,
            n_steps=max(2048 // n_envs, 64),
            batch_size=512,
            n_epochs=5,
            gamma=0.995,
            gae_lambda=0.98,
            clip_range=0.15,
            ent_coef=0.02,  # Encourage exploration
        )
    else:
        model = MaskablePPO(
            "MlpPolicy",
            env,
            policy_kwargs=dict(net_arch=[512, 512]),
            verbose=verbose,
            tensorboard_log=tb_log,
            learning_rate=2e-4,
            n_steps=max(2048 // n_envs, 64),
            batch_size=512,
            n_epochs=5,
            gamma=0.995,
            gae_lambda=0.98,
            clip_range=0.15,
            ent_coef=0.02,  # Encourage exploration
        )
    from stable_baselines3.common.callbacks import CheckpointCallback
    
    os.makedirs("./checkpoints/", exist_ok=True)
    checkpoint_callback = CheckpointCallback(
        save_freq=50_000,
        save_path='./checkpoints/',
        name_prefix=save_name,
        save_replay_buffer=False,
        save_vecnormalize=False,
    )
    
    try:
        from stable_baselines3.common.callbacks import CallbackList
        callbacks = CallbackList([checkpoint_callback, ScoreLoggingCallback()])
        model.learn(total_timesteps=timesteps, callback=callbacks)
    except KeyboardInterrupt:
        print("\n[!] Entrenamiento interrumpido por el usuario (Ctrl+C). Guardando progreso...")
    finally:
        model.save(save_name)
        print(f"\n[OK] Model saved to {save_name}.zip")
        env.close()
    
    return model

def train_standard_ppo(timesteps, save_name, tb_log):
    """Train using standard PPO (no action masks - simpler but less efficient)."""
    from stable_baselines3 import PPO
    from stable_baselines3.common.monitor import Monitor
    
    env = make_env(0)()
    env = Monitor(env)
    
    print(f"Training PPO for {timesteps:,} timesteps...")
    print(f"Observation space: {env.observation_space}")
    print(f"Action space: {env.action_space}")
    
    model = PPO(
        "MlpPolicy",
        env,
        verbose=1,
        tensorboard_log=tb_log,
        learning_rate=3e-4,
        n_steps=2048,
        batch_size=64,
        n_epochs=10,
        gamma=0.99,
    )
    
    model.learn(total_timesteps=timesteps)
    model.save(save_name)
    print(f"\n[OK] Model saved to {save_name}.zip")
    
    env.close()
    return model

def evaluate(model_path, n_episodes=10, maskable=True):
    """Load a trained model and evaluate its performance."""
    if maskable:
        from sb3_contrib import MaskablePPO
        from sb3_contrib.common.wrappers import ActionMasker
        model = MaskablePPO.load(model_path)
    else:
        from stable_baselines3 import PPO
        model = PPO.load(model_path)
    
    env = make_env(0, core_only=False)()
    
    scores = []
    turns = []
    
    for ep in range(n_episodes):
        obs, _ = env.reset()
        total_reward = 0.0
        
        while True:
            if maskable:
                action, _ = model.predict(obs, action_masks=env.action_masks())
            else:
                action, _ = model.predict(obs, deterministic=True)
            
            obs, reward, terminated, truncated, info = env.step(action)
            total_reward += reward
            
            if terminated or truncated:
                break
        
        scores.append(env.unwrapped.engine.score)
        turns.append(env.unwrapped.engine.total_turns)
        print(f"  Episode {ep+1}: score={scores[-1]:,}, turns={turns[-1]}")
    
    print(f"\nResults over {n_episodes} episodes:")
    print(f"  Avg Score: {sum(scores)/len(scores):,.0f}")
    print(f"  Avg Turns: {sum(turns)/len(turns):.0f}")
    print(f"  Best Score: {max(scores):,}")
    
    env.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train RL agent for Pixel Defenders")
    parser.add_argument("--timesteps", type=int, default=100_000, help="Training timesteps")
    parser.add_argument("--save", type=str, default="pdp_agent", help="Model save name")
    parser.add_argument("--load", type=str, default=None, help="Load a pretrained model (e.g. from Behavior Cloning)")
    parser.add_argument("--eval", type=str, default=None, help="Evaluate model at path")
    parser.add_argument("--episodes", type=int, default=10, help="Evaluation episodes")
    parser.add_argument("--no-mask", action="store_true", help="Use standard PPO instead of MaskablePPO")
    parser.add_argument("--tb", type=str, default="./tb_logs/", help="TensorBoard log directory")
    parser.add_argument("--envs", type=int, default=1, help="Number of parallel environments (SubprocVecEnv)")
    parser.add_argument("--silent", action="store_true", help="Set verbose=0 to hide logs and speed up training")
    parser.add_argument("--allow-loops", action="store_true", help="Disable core_gameplay_only (allows Undo and Storage)")
    args = parser.parse_args()
    
    if args.eval: # Evaluate mode is always single-env for simplicity
        evaluate(args.eval, args.episodes, maskable=not args.no_mask)
    else:
        verbose_level = 0 if args.silent else 1
        core_only = not args.allow_loops
        
        if args.no_mask:
            train_standard_ppo(args.timesteps, args.save, args.tb)
        else:
            train_maskable_ppo(args.timesteps, args.save, args.tb, args.load, args.envs, verbose_level, core_only)
