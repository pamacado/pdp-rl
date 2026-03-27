## TL;DR

I decompiled an old Android match-3 style game and translated one of its game modes to python with the help of LLMs. I then used reinforcement learning on it to see if it could beat my score. It didn't.

# Pixel Defenders Puzzle: RL Engine & Emulator

This repository contains a functional Python port of the Endless Mode from the mobile game Pixel Defenders Puzzle, alongside a custom Gymnasium environment designed to train Reinforcement Learning agents to play the game using Proximal Policy Optimization (PPO).

<p align="center">
  <img src="docs/pdpem.png" width="320" />
</p>


## What's inside

The project has 2 parts: the game engine and the RL training pipeline.

### The game engine
- `core/`: Contains the pure Python logic (`engine.py`, `board.py`, `unit_util.py`, `units_data.py`). 
- `gui/`: Contains the visual rendering logic (`renderer.py`) that handles drawing the board.
- `main_gui.py`: The PyGame visual wrapper. Play the game natively like the original version.
- `main_cli.py`: A lightweight Terminal-based version for debugging states without the need of rendering.

<p align="center">
  <img src="docs/pdpp.jpg" width="680" />
</p>


### The RL pipeline
- `pixel_defenders_env.py`: A `gymnasium.Env` wrapper that translates the game board into a 2,095-element one-hot numeric tensor so a Neural Network can see what's happening.
- `train_rl.py`: The script configured to spin up `N` parallel CPU cores (`--envs`) running the game simultaneously, using `stable-baselines3`'s `MaskablePPO` to evaluate strategies over millions of simulated steps.
- `pretrain_rl.py`: A Behavior Cloning (Imitation Learning) script that forces an untrained agent to copy a human expert's playstyle before touching PPO.

##  Installation

```bash
# Clone the repository and install the dependencies
pip install -r requirements.txt
```

*(Note: If you only want to play the game and don't care about training the AI, you only need `pygame` and `numpy`).*

## Playing the game

To just play the emulator and verify the gameplay:
```bash
python main_gui.py
```
**Controls:**
- Left Click: Place unit / Interact with Shop
- Spacebar: Use Undo
- ESC / Window Close: Exit

### Recording expert data for behavior cloning
If you want to teach the AI your personal strategy, you can record your own games. Every click you make is logged into a machine-readable tensor dataset.
```bash
python main_gui.py --record human_expert.npz
```
Play until you lose or want to quit. The file `human_expert.npz` will be generated locally.

## Training the agent

This architecture uses a `[512, 512]` fully connected network to map the 6x6 spatial state.

I discovered that Tabula Rasa (training perfectly from scratch using pure random noise) hits a hard mathematical ceiling around 15,000 points. My strategy used to get in the neighbourhood of 8000000. The agent learns to execute small merges, but I think the probability of randomly chaining a 40-step merge strategy is too low to discover it without further help.

<p align="center">
  <img src="docs/rlop.jpg" width="301" />
</p>

Therefore, I tried to use behavior cloning (Warm Start) followed by some fine tuning.

### 1. Behavior cloning
Before starting training, I pushed it to mimic a recorded game of mine with the hopes that it learned higher level merging strategies.

```bash
# Trains a [512, 512] network to mimic your recorded dataset
python pretrain_rl.py --data human_expert.npz --save pdp_human --epochs 100
```

### 2. Fine tuning
Once the `.zip` model has your gameplay, you can load it so it can start training with your knowledge. 

```bash
# Example running on 36 parallel CPU threads, loading the human clone
python train_rl.py --timesteps 500000000 --save pdp_agent_pure_v1 --load pdp_human.zip --envs 36 --allow-loops
```

** Important hyperparameters info for fine tuning:**
When using `--load` to fine tune a behavior cloned agent, you must use very accurate hyperparameters to prevent catastrophic forgetting. Inside `train_rl.py`, the `if load_path:` block handles this automatically:
- `learning_rate` must be tiny (e.g., `1e-5`).
- `clip_range` must be tight (e.g., `0.05`).
- `ent_coef` must be `0.0` (Do not force random noise on an expert policy).

If you are training tabula rasa (from scratch, no `--load`), the `else` block automatically activates the brute force config (`LR=2e-4`, `ent_coef=0.02`) to explore aggressively.

## Evaluating the AI player

You can inject the trained `.zip` model directly back into the GUI to see how it plays.

```bash
# Launch the GUI in AI Observer Mode
python main_gui.py --ai pdp_agent_pure_v1.zip
```
Press the `SPACEBAR` to force the AI to execute its next evaluated move. You can spam spacebar to speed up, or press it slowly to analyze its decisions frame by frame.

---

### Some other details
If you plan to resume this project, keep these technical details in mind:
- The `pixel_defenders_env.py` has a strict anti-loop mechanism. If the score doesn't strictly increase over 10 consecutive non-merge actions (e.g., swapping and undoing endlessly), the env punishes the AI with a Game Over. This prevents it from finding infinite reward exploits.
- Reward shaping maps actual game points to small floats (`reward = score_delta / 100.0`) to prevent gradients from exploding. Adjust these if you alter the game's point system.
- `MaskablePPO` from `sb3-contrib` is strictly required. Vanilla PPO will crash attempting to place units outside boundaries or onto occupied tiles. The action mask dynamically cuts the probability tree in real-time.

## Things I would try next
- Record thousands of my games, but that takes way too much time.
- Modify the reward function, rewarding more high level merges, using the anti-pixel (or void) on tier 5 units, or having the board clean of pieces.
- Spend more time fine tuning, trying bigger neural networks like [1024,512,256] or letting the computer run longer. Doubt that helps.