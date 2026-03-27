import os
import argparse
import numpy as np
import torch as th
from torch.utils.data import DataLoader, TensorDataset
from sb3_contrib import MaskablePPO
from pixel_defenders_env import PixelDefendersEnv
from stable_baselines3.common.utils import set_random_seed

def pretrain(data_path, model_name, epochs=20, batch_size=64, learning_rate=1e-4):
    print(f"Loading expert data from {data_path}...")
    data = np.load(data_path)
    expert_obs = data['obs']
    expert_actions = data['actions']

    print(f"Data Loaded: {len(expert_obs)} states.")

    # Convert to Tensors
    obs_tensor = th.tensor(expert_obs, dtype=th.float32)
    actions_tensor = th.tensor(expert_actions, dtype=th.int64)

    dataset = TensorDataset(obs_tensor, actions_tensor)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=True)

    # Create Environment and Model with massive brain capacity
    env = PixelDefendersEnv()
    model = MaskablePPO(
        "MlpPolicy", 
        env, 
        verbose=1,
        policy_kwargs=dict(net_arch=[512, 512])
    )

    # Reference to policy
    policy = model.policy
    optimizer = th.optim.Adam(policy.parameters(), lr=learning_rate)
    
    # Simple Behavior Cloning Loop
    print(f"Starting Pre-training (Behavior Cloning) for {epochs} epochs...")
    policy.train()
    
    for epoch in range(epochs):
        epoch_loss = 0
        for obs, action in loader:
            optimizer.zero_grad()
            
            # Forward pass: get log probabilities of actions
            dist = policy.get_distribution(obs)
            log_prob = dist.log_prob(action)
            
            # Loss is negative log likelihood (minimize -log_prob)
            loss = -log_prob.mean()
            
            loss.backward()
            optimizer.step()
            
            epoch_loss += loss.item()
            
        print(f"Epoch {epoch+1}/{epochs} | Loss: {epoch_loss/len(loader):.4f}")

    print(f"Pre-training complete. Saving model to {model_name}.zip")
    model.save(model_name)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=str, required=True, help="Path to expert recording (.npz)")
    parser.add_argument("--save", type=str, default="pdp_agent_expert", help="Save name for model")
    parser.add_argument("--epochs", type=int, default=50)
    args = parser.parse_args()

    pretrain(args.data, args.save, epochs=args.epochs)
