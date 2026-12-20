
import asyncio
from services.ai_analysis import analyze_with_ai


test_ads = [
    {
        "name": "Suspicious advertisement",
        "text": """
        We offer a guaranteed job abroad.
        No experience required.
        Pay a registration fee of $100 before receiving your contract.
        """
    },
    {
        "name": "Ordinary advertisement",
        "text": """
        We are hiring a warehouse assistant.
        Salary: $800 per month.
        Working hours: Monday to Friday.
        Apply through our official company website.
        No application fee is required.
        """
    },
    {
        "name": "Ambiguous advertisement",
        "text": """
        International company hiring workers abroad.
        Salary up to $2500.
        Accommodation provided.
        Contact us privately for more information.
        """
    }
]


async def main():
    for ad in test_ads:
        print("\n" + "=" * 50)
        print(ad["name"])
        print("=" * 50)

        try:
            result = await analyze_with_ai(ad["text"], [])
            print(result)

        except Exception as e:
            print("AI Error:", e)


if __name__ == "__main__":
    asyncio.run(main())
