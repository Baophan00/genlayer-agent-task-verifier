import { ethers } from "ethers";
import { GenLayerJSClient, StudioNetwork } from "@genlayer-js/sdk";

const client = new GenLayerJSClient({
  ...StudioNetwork,
});

async function main() {
  const contractPath = "./contracts/agent_task_proof_verifier.py";
  
  const result = await client.deployContract({
    contractPath,
    contractName: "AgentTaskProofVerifier",
    constructorArgs: [],
  });
  
  console.log("Deployed contract address:", result.contractAddress);
  console.log("Transaction hash:", result.txHash);
  console.log("Explorer URL:", `https://explorer-studio.genlayer.com/tx/${result.txHash}`);
}

main().catch(console.error);
