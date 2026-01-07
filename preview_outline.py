import asyncio
from content_gen.generators import StoryGenerator

async def main():
    gen = StoryGenerator()
    
    # 1. Concept
    print("--- GENERATING CONCEPT ---")
    concept = await gen.generate_concept()
    print(concept)
    print("\n" + "="*50 + "\n")
    
    # 2. Outline
    print("--- GENERATING OUTLINE ---")
    outline = await gen.generate_outline()
    print(outline)

if __name__ == "__main__":
    asyncio.run(main())
