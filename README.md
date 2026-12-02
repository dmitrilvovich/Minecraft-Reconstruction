# Minecraft Reconstruction (mcr)

Minecraft Reconstruction is a personal project I'm working on to reconstruct Minecraft structures from one or more 2D images and export the result as an actual Minecraft build or schematic.

## How it works

The idea is to reconstruct a structure directly using Minecraft's grid and legal block states, instead of first making a general 3D model and trying to turn that into blocks afterward.

Given a screenshot, a known camera, and a region of the world to reconstruct, the program tries to find the block configuration that best explains the image. It traces rays through possible blocks to work out which surfaces would be visible, predicts their appearance using Minecraft's geometry and textures, and compares that prediction with the screenshot.

The difficult part is the number of possibilities. Even a small structure can have an enormous number of possible block configurations, so checking every one isn't realistic. The solver uses constraint propagation and **branch-and-bound** to narrow things down. For each unexplored branch, it calculates an optimistic lower bound on the image error. If even that best-case error is worse than the best solution found so far, the whole branch can be discarded without checking the individual worlds inside it.

There's also the problem of ambiguity. Different structures can produce the same image, especially when blocks are hidden. Instead of just returning one structure and assuming it's the right one, the solver can certify the global optimum and keep track of which block states are fixed across all optimal solutions and which ones remain uncertain.

The current experiments use known cameras, a fixed reconstruction volume, and a limited palette of legal block states. The main implementation is written in C++20.

## First results

I tested the reconstruction on a small house captured in Minecraft, first with an open entrance and then with the entrance filled with stone bricks. Each screenshot was reconstructed independently, without giving the solver the layout of the house. The search covered a **5 × 6 × 5** region (150 block positions), with **13 possible states at every position**, including air.

These are the two Minecraft screenshots used as the reconstruction targets. The entrance is open in the first one and filled with stone bricks in the second. Both were captured from the same camera position.

| Open entrance — input screenshot | Filled entrance — input screenshot |
|---|---|
| ![Original Minecraft screenshot of the house with an open entrance](images/house-input-open.png) | ![Original Minecraft screenshot of the house with a filled entrance](images/house-input-filled.png) |

These are the reconstructions placed back into Minecraft. I took screenshots from the front and from behind, where you can see the missing parts of the structures more clearly.

**Front views**

| Open entrance — reconstruction | Filled entrance — reconstruction |
|---|---|
| ![Reconstructed open-entrance house, front view](images/house-open-front.png) | ![Reconstructed filled-entrance house, front view](images/house-filled-front.png) |

**Views from behind**

| Open entrance — reconstruction | Filled entrance — reconstruction |
|---|---|
| ![Reconstructed open-entrance house, view from behind](images/house-open-back.png) | ![Reconstructed filled-entrance house, view from behind](images/house-filled-back.png) |

Using the four-direction footprint model, the solver uniquely identified **80 of 150 block states** in the open house and **74 of 150** in the filled house. It identified both entrances correctly, and the original house was among the globally optimal solutions in both cases.

Once the rendering data was prepared, the solver found and certified an optimal reconstruction in about **0.13 seconds for the open house** and **0.11 seconds for the filled house**.

These aren't complete copies of the original houses. A lot of positions are still ambiguous, and the exported builds show just one of the optimal ways of filling in those unknowns. The rear views make that especially clear. The structural results were certified, but the strict appearance checks still found differences between the renderer and Minecraft, so the overall experiment remains **PARTIAL**.

The full details are in the [house experiment results](results/house-opening-real/attempt-02/) and [Minecraft export](apps/house_export/).
