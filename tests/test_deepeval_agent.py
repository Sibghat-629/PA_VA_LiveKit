import pytest
from deepeval import assert_test
from deepeval.test_case import LLMTestCase
from deepeval.metrics import FaithfulnessMetric, AnswerRelevancyMetric

# This is a template for evaluating your agent's property search accuracy.
# We compare the "Actual Output" (what the agent said) against the "Retrieval Context" (the data from your DB).

def test_property_search_faithfulness():
    # Example scenario: User asks for a 10 Marla plot in Lahore under 2 Crore.
    # We simulate what the DB returned and what the agent said based on it.
    
    retrieval_context = [
        "Property ID 123: 10 Marla Residental Plot in DHA Phase 6, Lahore. Price: 1.8 Crore PKR.",
        "Property ID 456: 10 Marla Plot in Bahria Town, Lahore. Price: 1.6 Crore PKR."
    ]
    
    actual_output = "I found two great options for you in Lahore. One is a 10 Marla plot in DHA Phase 6 for 1.8 Crore, and another one in Bahria Town for 1.6 Crore."
    
    # We evaluate if the agent was faithful to the database data (no hallucinations)
    metric = FaithfulnessMetric(threshold=0.7)
    test_case = LLMTestCase(
        input="Find me a 10 Marla plot in Lahore under 2 Crore.",
        actual_output=actual_output,
        retrieval_context=retrieval_context
    )
    
    assert_test(test_case, [metric])

def test_answer_relevancy():
    input_queries = "What is the price of a 5 Marla plot in Karachi?"
    actual_output = "Plots in Karachi vary by locality. For 5 Marla, prices in prime areas like Clifton or DHA start from 70 Lakh and can go up to 1.5 Crore."
    
    metric = AnswerRelevancyMetric(threshold=0.7)
    test_case = LLMTestCase(
        input=input_queries,
        actual_output=actual_output
    )
    
    assert_test(test_case, [metric])

if __name__ == "__main__":
    print("🚀 Run this test using: deepeval test run tests/test_deepeval_agent.py")
