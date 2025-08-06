# app/utils/dummy_data_loader.py - Updated for Pinecone
from typing import List
import logging
from datetime import datetime

from app.models.schemas import TextChunk, CompanyInfo, Currency
from app.services.vector_store import VectorStore
from app.services.embedding_service import EmbeddingService

logger = logging.getLogger(__name__)

async def load_dummy_financial_data(vector_store: VectorStore, embedding_service: EmbeddingService):
    """Load dummy financial data for testing and demonstration with Pinecone"""
    
    dummy_financial_chunks = [
        # TechCorp Solutions (USD) - Multiple chunks for better retrieval
        TextChunk(
            chunk_id="techcorp_2024_revenue_overview",
            content="TechCorp Solutions reported exceptional financial performance in 2024. The company achieved total revenue of $1,742.8 million, representing a significant 17.3% increase from the previous year's revenue of $1,485.2 million. TechCorp operates primarily in the software and technology sector, developing enterprise software solutions and cloud services. The company's strong revenue growth was driven by increased demand for digital transformation services and cloud migration solutions.",
            metadata={
                "company_name": "TechCorp Solutions",
                "industry": "Technology",
                "currency": "USD",
                "financial_years": [2024, 2023],
                "document_type": "annual_report",
                "document_id": "techcorp_annual_2024",
                "filename": "techcorp_annual_report_2024.pdf",
                "contains_financial_data": True,
                "chunk_index": 0
            },
            source_document="techcorp_annual_2024",
            chunk_index=0
        ),
        
        TextChunk(
            chunk_id="techcorp_2024_profitability",
            content="TechCorp Solutions demonstrated strong profitability metrics in fiscal year 2024. The company achieved net income of $313.6 million, maintaining an impressive 18% net profit margin. EBITDA reached $522.8 million with a robust 30% EBITDA margin, showcasing operational efficiency and cost management. Gross profit was $1,220.6 million with a 70% gross margin, indicating strong pricing power and efficient service delivery.",
            metadata={
                "company_name": "TechCorp Solutions",
                "industry": "Technology",
                "currency": "USD",
                "financial_years": [2024],
                "document_type": "annual_report",
                "document_id": "techcorp_annual_2024",
                "filename": "techcorp_annual_report_2024.pdf",
                "contains_financial_data": True,
                "chunk_index": 1
            },
            source_document="techcorp_annual_2024",
            chunk_index=1
        ),
        
        TextChunk(
            chunk_id="techcorp_2024_growth_drivers",
            content="TechCorp Solutions' growth was primarily driven by its cloud services division, which grew 35% year-over-year, contributing $610.0 million to total revenue. The AI and machine learning solutions segment also showed strong performance with 28% growth, generating $348.6 million. Traditional software licensing remained stable at $522.2 million. The company's subscription-based revenue model now accounts for 75% of total revenue, providing predictable recurring income.",
            metadata={
                "company_name": "TechCorp Solutions",
                "industry": "Technology",
                "currency": "USD",
                "financial_years": [2024],
                "document_type": "annual_report",
                "document_id": "techcorp_annual_2024",
                "filename": "techcorp_annual_report_2024.pdf",
                "contains_financial_data": True,
                "chunk_index": 2
            },
            source_document="techcorp_annual_2024",
            chunk_index=2
        ),
        
        # Bharat Manufacturing (INR) - Detailed financial data
        TextChunk(
            chunk_id="bharat_2024_performance_overview",
            content="Bharat Manufacturing Ltd, a leading Indian manufacturing company, recorded outstanding financial performance in 2024. The company achieved total revenue of ₹3,425 crores (approximately $411 million USD), up from ₹2,890 crores in 2023, demonstrating strong growth of 18.5%. The company operates in automotive components manufacturing, steel processing, and industrial machinery production across 15 manufacturing facilities in India.",
            metadata={
                "company_name": "Bharat Manufacturing",
                "industry": "Manufacturing",
                "currency": "INR",
                "financial_years": [2024, 2023],
                "document_type": "annual_report",
                "document_id": "bharat_manufacturing_2024",
                "filename": "bharat_manufacturing_annual_2024.pdf",
                "contains_financial_data": True,
                "chunk_index": 0
            },
            source_document="bharat_manufacturing_2024",
            chunk_index=0
        ),
        
        TextChunk(
            chunk_id="bharat_2024_profit_margins",
            content="Bharat Manufacturing reported net income of ₹359.6 crores in 2024, achieving a net profit margin of 10.5%. The company maintained a gross profit margin of 30% and EBITDA margin of 20%, reflecting efficient operations and cost control measures. Operating expenses were well-controlled at ₹685 crores, with employee costs representing 40% of total expenses. The company's cost-effective manufacturing processes and automation initiatives contributed to margin improvements.",
            metadata={
                "company_name": "Bharat Manufacturing",
                "industry": "Manufacturing",
                "currency": "INR",
                "financial_years": [2024],
                "document_type": "annual_report",
                "document_id": "bharat_manufacturing_2024",
                "filename": "bharat_manufacturing_annual_2024.pdf",
                "contains_financial_data": True,
                "chunk_index": 1
            },
            source_document="bharat_manufacturing_2024",
            chunk_index=1
        ),
        
        # EuroTech GmbH (EUR) - European automotive technology
        TextChunk(
            chunk_id="eurotech_2024_results_detail",
            content="EuroTech GmbH, a German automotive technology company, generated revenue of €1,282.3 million in 2024, compared to €1,068.6 million in 2023, representing 20% growth. The company specializes in electric vehicle components, autonomous driving systems, and advanced battery technology. Despite revenue growth, the company faces margin pressure due to substantial R&D investments of €192.3 million (15% of revenue) in electric and autonomous vehicle technologies.",
            metadata={
                "company_name": "EuroTech GmbH",
                "industry": "Automotive Technology",
                "currency": "EUR",
                "financial_years": [2024, 2023],
                "document_type": "annual_report",
                "document_id": "eurotech_annual_2024",
                "filename": "eurotech_annual_report_2024.pdf",
                "contains_financial_data": True,
                "chunk_index": 0
            },
            source_document="eurotech_annual_2024",
            chunk_index=0
        ),
        
        TextChunk(
            chunk_id="eurotech_2024_challenges",
            content="EuroTech GmbH reported net income of €64.1 million in 2024, reflecting a 5.0% net profit margin, down from 7.2% in 2023. The margin compression was primarily due to increased competition in the EV market and higher raw material costs. However, the company's strong order book of €2.1 billion provides revenue visibility for the next 18 months. EBITDA was €153.9 million with a 12% margin.",
            metadata={
                "company_name": "EuroTech GmbH",
                "industry": "Automotive Technology",
                "currency": "EUR",
                "financial_years": [2024, 2023],
                "document_type": "annual_report",
                "document_id": "eurotech_annual_2024",
                "filename": "eurotech_annual_report_2024.pdf",
                "contains_financial_data": True,
                "chunk_index": 1
            },
            source_document="eurotech_annual_2024",
            chunk_index=1
        ),
        
        # London Financial Services (GBP) - High-performing financial services
        TextChunk(
            chunk_id="london_financial_2024_outstanding",
            content="London Financial Services PLC achieved outstanding performance in 2024, establishing itself as a market leader in financial services. The company generated revenue of £817.6 million and net income of £189.7 million, representing an exceptional 23.2% net profit margin, the highest among peer financial service companies. The company provides investment banking, wealth management, and corporate finance services across Europe and North America.",
            metadata={
                "company_name": "London Financial Services",
                "industry": "Financial Services",
                "currency": "GBP",
                "financial_years": [2024],
                "document_type": "annual_report",
                "document_id": "london_financial_2024",
                "filename": "london_financial_annual_2024.pdf",
                "contains_financial_data": True,
                "chunk_index": 0
            },
            source_document="london_financial_2024",
            chunk_index=0
        ),
        
        # Sakura Electronics (JPY) - Struggling consumer electronics
        TextChunk(
            chunk_id="sakura_2024_challenges_detail",
            content="Sakura Electronics KK faced significant challenges in 2024 in the highly competitive consumer electronics market. The company reported revenue of ¥574.6 billion but experienced a net loss of ¥46.0 billion, resulting in a -8.0% net profit margin. The losses were primarily due to intense price competition in smartphones and gaming devices, along with supply chain disruptions and elevated component costs. The company is implementing a restructuring plan to return to profitability.",
            metadata={
                "company_name": "Sakura Electronics",
                "industry": "Consumer Electronics",
                "currency": "JPY",
                "financial_years": [2024],
                "document_type": "annual_report",
                "document_id": "sakura_electronics_2024",
                "filename": "sakura_electronics_annual_2024.pdf",
                "contains_financial_data": True,
                "chunk_index": 0
            },
            source_document="sakura_electronics_2024",
            chunk_index=0
        ),
        
        # Maple Resources (CAD) - Canadian natural resources
        TextChunk(
            chunk_id="maple_2024_steady_performance",
            content="Maple Resources Inc demonstrated steady performance in 2024 in the natural resources sector. The company achieved revenue of CAD $1,481.2 million and net income of CAD $55.6 million, maintaining a 3.8% net profit margin. The company operates mining and forestry operations across Canada and has benefited from stable commodity prices. EBITDA was CAD $177.7 million with a 12% margin, reflecting the capital-intensive nature of the business.",
            metadata={
                "company_name": "Maple Resources",
                "industry": "Natural Resources",
                "currency": "CAD",
                "financial_years": [2024],
                "document_type": "annual_report",
                "document_id": "maple_resources_2024",
                "filename": "maple_resources_annual_2024.pdf",
                "contains_financial_data": True,
                "chunk_index": 0
            },
            source_document="maple_resources_2024",
            chunk_index=0
        ),
        
        # Comparative analysis and industry insights
        TextChunk(
            chunk_id="industry_comparison_2024",
            content="Industry analysis for 2024 reveals significant performance variations across sectors. Technology companies like TechCorp Solutions maintain the highest profit margins at 18%, driven by scalable software models and high-value services. Financial services companies such as London Financial Services lead with exceptional 23.2% margins due to fee-based revenue streams. Manufacturing companies like Bharat Manufacturing operate at 10.5% margins, while natural resources companies like Maple Resources maintain modest 3.8% margins due to commodity pricing pressures.",
            metadata={
                "company_name": "Multiple",
                "industry": "Cross-Industry",
                "currency": "Multiple",
                "financial_years": [2024],
                "document_type": "industry_analysis",
                "document_id": "industry_analysis_2024",
                "filename": "cross_industry_analysis_2024.pdf",
                "contains_financial_data": True,
                "chunk_index": 0
            },
            source_document="industry_analysis_2024",
            chunk_index=0
        ),
        
        # Historical trends and growth patterns
        TextChunk(
            chunk_id="techcorp_historical_growth",
            content="TechCorp Solutions has demonstrated exceptional growth trajectory over the past three years, showcasing consistent market expansion and operational excellence. Revenue progression shows: 2022 revenue $1,250.5 million, 2023 revenue $1,485.2 million, and 2024 revenue $1,742.8 million. This represents a compound annual growth rate (CAGR) of approximately 18% over the three-year period, significantly outperforming industry averages of 8-12% for technology companies.",
            metadata={
                "company_name": "TechCorp Solutions",
                "industry": "Technology",
                "currency": "USD",
                "financial_years": [2022, 2023, 2024],
                "document_type": "trend_analysis",
                "document_id": "techcorp_trend_analysis",
                "filename": "techcorp_three_year_trends.pdf",
                "contains_financial_data": True,
                "chunk_index": 0
            },
            source_document="techcorp_trend_analysis",
            chunk_index=0
        ),
        
        # Market outlook and future projections
        TextChunk(
            chunk_id="market_outlook_2025",
            content="Market outlook for 2025 indicates continued growth in technology and financial services sectors. Technology companies are expected to benefit from AI adoption and cloud migration trends, with projected growth rates of 15-20%. Manufacturing companies face headwinds from supply chain challenges but automation investments should drive efficiency. Financial services companies are positioned for steady growth with interest rate stabilization. Natural resources companies depend heavily on commodity price cycles and geopolitical factors.",
            metadata={
                "company_name": "Market Analysis",
                "industry": "Market Research",
                "currency": "Multiple",
                "financial_years": [2025],
                "document_type": "market_outlook",
                "document_id": "market_outlook_2025",
                "filename": "market_outlook_report_2025.pdf",
                "contains_financial_data": True,
                "chunk_index": 0
            },
            source_document="market_outlook_2025",
            chunk_index=0
        )
    ]
    
    try:
        logger.info("Starting to load dummy financial data into Pinecone...")
        
        # Add chunks to Pinecone vector store
        success = await vector_store.add_chunks(dummy_financial_chunks, use_openai_embeddings=True)
        
        if success:
            logger.info(f"Successfully loaded {len(dummy_financial_chunks)} dummy financial data chunks into Pinecone")
            
            # Verify the data was loaded by getting stats
            stats = await vector_store.get_collection_stats()
            logger.info(f"Pinecone index now contains {stats.get('total_chunks', 0)} total chunks")
            logger.info(f"Companies in index: {stats.get('companies', [])}")
            
        else:
            logger.error("Failed to load dummy financial data into Pinecone")
            
    except Exception as e:
        logger.error(f"Error loading dummy data into Pinecone: {e}")
        raise

async def verify_pinecone_data(vector_store: VectorStore):
    """Verify that data was properly loaded into Pinecone"""
    
    try:
        # Test search functionality
        test_queries = [
            "TechCorp revenue 2024",
            "Bharat Manufacturing profit margin",
            "London Financial Services performance",
            "industry comparison technology financial"
        ]
        
        logger.info("Testing Pinecone search functionality...")
        
        for query in test_queries:
            results = await vector_store.search_similar(query, max_results=3)
            logger.info(f"Query: '{query}' - Found {len(results)} results")
            
            for i, result in enumerate(results):
                logger.info(f"  Result {i+1}: Score {result.similarity_score:.3f} - {result.metadata.get('company_name', 'Unknown')}")
        
        logger.info("Pinecone search verification completed successfully")
        
    except Exception as e:
        logger.error(f"Error verifying Pinecone data: {e}")
        raise