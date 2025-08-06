# app/services/llm_service.py - Updated for hybrid setup (Azure OpenAI for LLM)
import openai
from typing import List, Dict, Any, Optional, Tuple
import logging
import json
import re
from datetime import datetime

from app.config import settings
from app.models.schemas import RetrievedDocument, QueryResponse, CompanyFinancials, ConversationTurn
from app.services.vector_store import VectorStore

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self):
        self.llm_config = settings.get_llm_config()
        self.openai_client = None
        self.model = None
        self.vector_store = VectorStore()
        
        # Initialize OpenAI client based on configuration
        self._initialize_llm_client()
        
        # Financial domain prompts
        self.system_prompt = """You are a financial data analyst AI assistant. Your role is to provide clear, concise answers about financial data.

Key guidelines:
- Provide direct, factual answers based on the financial data provided
- Include specific numbers and currency information
- Avoid unnecessary calculations or detailed explanations unless specifically requested
- Focus on the facts and figures from the data
- Keep responses professional and concise
- If asked about growth or trends, provide the actual figures without detailed calculations
- Use conversation history to provide context-aware responses
- When referencing previous questions or answers, be clear and specific

When responding:
- Answer the question directly
- Use specific data from the provided financial information
- Keep explanations brief and focused
- Avoid verbose analysis unless specifically requested
- Consider the conversation history for context"""

    def _initialize_llm_client(self):
        """Initialize LLM client based on configuration (Azure or regular OpenAI)"""
        try:
            if self.llm_config["provider"] == "azure":
                # Azure OpenAI configuration
                self.openai_client = openai.AsyncAzureOpenAI(
                    api_key=self.llm_config["api_key"],
                    azure_endpoint=self.llm_config["endpoint"],
                    api_version=self.llm_config["api_version"]
                )
                self.model = self.llm_config["gpt_deployment"]
                logger.info(f"Azure OpenAI LLM client initialized - Deployment: {self.model}")
                
            elif self.llm_config["provider"] == "openai":
                # Regular OpenAI configuration
                self.openai_client = openai.AsyncOpenAI(
                    api_key=self.llm_config["api_key"]
                )
                self.model = self.llm_config["llm_model"]
                logger.info(f"Regular OpenAI LLM client initialized - Model: {self.model}")
                
            else:
                # No LLM available
                self.openai_client = None
                self.model = None
                logger.warning("No LLM service available - using local responses only")
                
        except Exception as e:
            logger.error(f"Failed to initialize LLM client: {e}")
            self.openai_client = None
            self.model = None

    async def generate_response(self, query: str, 
                              retrieved_docs: List[RetrievedDocument],
                              filters: Optional[Dict[str, Any]] = None,
                              financial_data: Optional[List[CompanyFinancials]] = None,
                              conversation_history: Optional[List[ConversationTurn]] = None) -> QueryResponse:
        """Generate a response to the user query using retrieved documents, structured financial data, and conversation history"""
        
        start_time = datetime.now()
        
        try:
            # Prepare context from retrieved documents
            context = self._prepare_context(retrieved_docs)
            
            # Add structured financial data to context if available
            if financial_data:
                logger.info(f"Processing {len(financial_data)} companies with structured financial data")
                financial_context = self._prepare_financial_context(financial_data)
                context += "\n\n" + financial_context
                logger.info(f"Financial context length: {len(financial_context)} characters")
            else:
                logger.info("No structured financial data provided")
            
            # Create the prompt with conversation history
            user_prompt = self._create_user_prompt_with_history(query, context, filters, conversation_history)
            
            # Generate response
            if self.openai_client and self.model:
                response = await self._call_llm_api(user_prompt)
                print("RAW LLM OUTPUT:", response)  # Debug: log the raw LLM output
            else:
                response = self._generate_fallback_response(query, retrieved_docs)
            
            # Calculate confidence score
            confidence = self._calculate_confidence(query, retrieved_docs, response)
            
            # Calculate processing time
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return QueryResponse(
                answer=response,
                sources=retrieved_docs,
                confidence_score=confidence,
                processing_time=processing_time,
                query_id=f"query_{int(datetime.now().timestamp())}"
            )
            
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            
            # Return fallback response
            processing_time = (datetime.now() - start_time).total_seconds()
            return QueryResponse(
                answer=f"I apologize, but I encountered an error while processing your query: {str(e)}. Please try rephrasing your question or contact support if the issue persists.",
                sources=retrieved_docs,
                confidence_score=0.0,
                processing_time=processing_time,
                query_id=f"error_{int(datetime.now().timestamp())}"
            )

    def _prepare_context(self, retrieved_docs: List[RetrievedDocument]) -> str:
        """Prepare context from retrieved documents"""
        
        if not retrieved_docs:
            return "No relevant financial documents found."
        
        context_parts = []
        
        for i, doc in enumerate(retrieved_docs):
            # Add document information
            source_info = f"Source {i+1}: {doc.source}"
            if doc.metadata.get('company_name'):
                source_info += f" - Company: {doc.metadata['company_name']}"
            if doc.metadata.get('currency'):
                source_info += f" - Currency: {doc.metadata['currency']}"
            if doc.metadata.get('financial_years'):
                years = doc.metadata['financial_years']
                if isinstance(years, list) and years:
                    source_info += f" - Years: {', '.join(map(str, years))}"
            
            context_parts.append(f"{source_info}\nContent: {doc.content}\n")
        
        return "\n---\n".join(context_parts)

    def _prepare_financial_context(self, financial_data: List[CompanyFinancials]) -> str:
        """Prepare structured financial data for LLM context"""
        if not financial_data:
            return ""
        
        context_parts = ["STRUCTURED FINANCIAL DATA:"]
        
        for company in financial_data:
            company_info = f"\nCompany: {company.company_name}"
            if company.industry and company.industry != "Unknown":
                company_info += f" (Industry: {company.industry})"
            if company.currency:
                company_info += f" (Currency: {company.currency})"
            
            context_parts.append(company_info)
            
            for financial in company.financials:
                metric_info = f"  {financial.metric}:"
                for year, value in sorted(financial.values.items()):
                    metric_info += f" {year}: {value:,.2f}"
                context_parts.append(metric_info)
        
        return "\n".join(context_parts)

    def _create_user_prompt_with_history(self, query: str, context: str, 
                                       filters: Optional[Dict[str, Any]] = None,
                                       conversation_history: Optional[List[ConversationTurn]] = None) -> str:
        """Create user prompt with conversation history context"""
        
        prompt_parts = []
        
        # Add conversation history if available
        if conversation_history and len(conversation_history) > 0:
            history_text = "CONVERSATION HISTORY:\n"
            for turn in conversation_history:
                history_text += f"User: {turn.query}\nAssistant: {turn.response}\n"
            prompt_parts.append(history_text)
            prompt_parts.append("---")
        
        # Add current context
        prompt_parts.append("RELEVANT FINANCIAL DOCUMENTS:")
        prompt_parts.append(context)
        
        # Add filters if specified
        if filters:
            filter_text = "FILTERS:"
            for key, value in filters.items():
                filter_text += f"\n- {key}: {value}"
            prompt_parts.append(filter_text)
        
        # Add the current query
        prompt_parts.append(f"\nCURRENT QUERY: {query}")
        prompt_parts.append("\nPlease provide a clear, factual response based on the financial data above.")
        
        return "\n\n".join(prompt_parts)

    def _create_user_prompt(self, query: str, context: str, 
                           filters: Optional[Dict[str, Any]] = None) -> str:
        """Create user prompt (legacy method for backward compatibility)"""
        return self._create_user_prompt_with_history(query, context, filters, None)

    async def _call_llm_api(self, user_prompt: str) -> str:
        """Call LLM API (Azure OpenAI or regular OpenAI) to generate response"""
        
        try:
            response = await self.openai_client.chat.completions.create(
                model=self.model,  # This is deployment name for Azure or model name for OpenAI
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,  # Low temperature for factual responses
                max_tokens=1500,
                top_p=0.9
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"LLM API error: {e}")
            raise

    def _generate_fallback_response(self, query: str, 
                                  retrieved_docs: List[RetrievedDocument]) -> str:
        """Generate a fallback response when LLM is not available"""
        
        if not retrieved_docs:
            return "I don't have enough information to answer your question. Please try uploading relevant financial documents or rephrasing your query."
        
        # Simple response based on available documents
        doc_count = len(retrieved_docs)
        companies = set()
        years = set()
        
        for doc in retrieved_docs:
            if doc.metadata.get('company_name'):
                companies.add(doc.metadata['company_name'])
            if doc.metadata.get('financial_years'):
                years.update(doc.metadata['financial_years'])
        
        response = f"I found {doc_count} relevant document(s)"
        if companies:
            response += f" covering {len(companies)} company(ies): {', '.join(companies)}"
        if years:
            response += f" for years: {', '.join(map(str, sorted(years)))}"
        
        response += ". However, I'm currently unable to provide a detailed analysis. Please try again later or contact support."
        
        return response

    def _calculate_confidence(self, query: str, 
                            retrieved_docs: List[RetrievedDocument],
                            response: str) -> float:
        """Calculate confidence score based on query, retrieved docs, and response"""
        
        if not retrieved_docs:
            return 0.0
        
        # Base confidence on number of relevant documents
        base_confidence = min(len(retrieved_docs) / 5.0, 1.0)
        
        # Adjust based on average similarity scores
        avg_similarity = sum(doc.similarity_score for doc in retrieved_docs) / len(retrieved_docs)
        similarity_confidence = avg_similarity
        
        # Adjust based on response length (longer responses might indicate more confidence)
        response_confidence = min(len(response) / 500.0, 1.0)
        
        # Combine factors
        final_confidence = (base_confidence * 0.4 + 
                          similarity_confidence * 0.4 + 
                          response_confidence * 0.2)
        
        return min(final_confidence, 1.0)

    async def generate_financial_summary(self, company_name: str) -> str:
        """Generate a financial summary for a specific company"""
        
        try:
            # Import the financial data store service
            from app.services.financial_data_store import financial_data_store_service
            
            # First, try to get structured financial data (same as working query endpoint)
            all_financial_data = await financial_data_store_service.get_all_financial_data()
            
            if all_financial_data:
                # Look for the specific company in the financial data
                target_company = None
                for doc_data in all_financial_data:
                    for company in doc_data.companies:
                        # Normalize company names for comparison
                        if (company.company_name.lower() == company_name.lower() or 
                            company_name.lower() in company.company_name.lower() or
                            company.company_name.lower() in company_name.lower()):
                            target_company = company
                            break
                    if target_company:
                        break
                
                if target_company:
                    # Use the same approach as the working query endpoint
                    financial_context = self._prepare_financial_context([target_company])
                    prompt = f"""Based on the following financial data for {company_name}, provide a comprehensive summary of their key financial metrics and performance:

{financial_context}

Please include:
- Key revenue and profit figures
- Important trends or changes
- Any notable financial highlights
- Performance metrics and margins

Provide a clear, factual summary:"""
                    
                    if self.openai_client and self.model:
                        response = await self._call_llm_api(prompt)
                    else:
                        response = f"Financial summary for {company_name}: {financial_context}"
                    
                    return response
            
            # Fallback to vector search if no structured data found
            query = f"financial summary {company_name} revenue profit income"
            retrieved_docs = await self.vector_store.search_similar(
                query=query,
                filters={"company_name": company_name},
                max_results=5
            )
            
            if not retrieved_docs:
                return f"I don't have sufficient financial data for {company_name}. Please upload relevant documents."
            
            # Generate summary using LLM
            context = self._prepare_context(retrieved_docs)
            prompt = f"""Based on the following financial documents for {company_name}, provide a concise summary of their key financial metrics and performance:

{context}

Please include:
- Key revenue and profit figures
- Important trends or changes
- Any notable financial highlights

Provide a clear, factual summary:"""
            
            if self.openai_client and self.model:
                response = await self._call_llm_api(prompt)
            else:
                response = self._generate_fallback_response(f"summary for {company_name}", retrieved_docs)
            
            return response
            
        except Exception as e:
            logger.error(f"Error generating financial summary: {e}")
            return f"I encountered an error while generating the financial summary for {company_name}. Please try again."

    def _normalize_company_name(self, name: str) -> str:
        """Normalize company name for consistent matching"""
        if not name:
            return ""
        
        # Convert to lowercase and remove common suffixes
        normalized = name.lower().strip()
        suffixes = [' ltd', ' limited', ' inc', ' corporation', ' corp', ' co', ' plc', ' llc']
        
        for suffix in suffixes:
            if normalized.endswith(suffix):
                normalized = normalized[:-len(suffix)]
        
        return normalized.strip()

    async def _smart_search_for_company(self, company_name: str, query_suffix: str) -> List[RetrievedDocument]:
        """Smart search for company-specific information"""
        
        # Try exact company name first
        retrieved_docs = await self.vector_store.search_similar(
            query=f"{company_name} {query_suffix}",
            filters={"company_name": company_name},
            max_results=3
        )
        
        if retrieved_docs:
            return retrieved_docs
        
        # Try normalized company name
        normalized_name = self._normalize_company_name(company_name)
        if normalized_name != company_name.lower():
            retrieved_docs = await self.vector_store.search_similar(
                query=f"{normalized_name} {query_suffix}",
                filters={"company_name": normalized_name},
                max_results=3
            )
            if retrieved_docs:
                return retrieved_docs
        
        # Fallback to general search
        return await self.vector_store.search_similar(
            query=f"{company_name} {query_suffix}",
            max_results=3
        )

    async def compare_companies(self, companies: List[str], 
                              metric: str = "revenue") -> str:
        """Compare multiple companies on a specific metric"""
        
        try:
            if len(companies) < 2:
                return "Please provide at least two companies to compare."
            
            all_data = []
            
            for company in companies:
                # Search for company-specific financial data
                query = f"{company} {metric} financial data"
                retrieved_docs = await self._smart_search_for_company(company, f"{metric} financial")
                
                if retrieved_docs:
                    context = self._prepare_context(retrieved_docs)
                    all_data.append(f"Company: {company}\n{context}")
                else:
                    all_data.append(f"Company: {company}\nNo financial data available.")
            
            # Generate comparison using LLM
            comparison_context = "\n\n---\n\n".join(all_data)
            prompt = f"""Compare the following companies based on their {metric}:

{comparison_context}

Please provide a clear comparison including:
- Key figures for each company
- Relative performance
- Any notable differences or trends

Provide a factual comparison:"""
            
            if self.openai_client and self.model:
                response = await self._call_llm_api(prompt)
            else:
                response = f"I found data for {len([d for d in all_data if 'No financial data available' not in d])} out of {len(companies)} companies, but I'm unable to provide a detailed comparison at this time."
            
            return response
            
        except Exception as e:
            logger.error(f"Error comparing companies: {e}")
            return f"I encountered an error while comparing the companies. Please try again."

    async def analyze_trends(self, company_name: str, 
                           metric: str = "revenue") -> str:
        """Analyze trends for a specific company and metric"""
        
        try:
            # Search for historical data
            query = f"{company_name} {metric} trend historical data"
            retrieved_docs = await self._smart_search_for_company(company_name, f"{metric} historical trend")
            
            if not retrieved_docs:
                return f"I don't have sufficient historical data for {company_name}'s {metric}. Please upload more documents with historical information."
            
            # Generate trend analysis using LLM
            context = self._prepare_context(retrieved_docs)
            prompt = f"""Analyze the trend for {company_name}'s {metric} based on the following data:

{context}

Please provide:
- Key trend observations
- Growth or decline patterns
- Notable changes or inflection points
- Overall performance assessment

Provide a clear trend analysis:"""
            
            if self.openai_client and self.model:
                response = await self._call_llm_api(prompt)
            else:
                response = self._generate_fallback_response(f"trend analysis for {company_name} {metric}", retrieved_docs)
            
            return response
            
        except Exception as e:
            logger.error(f"Error analyzing trends: {e}")
            return f"I encountered an error while analyzing trends for {company_name}. Please try again."

    async def health_check(self) -> Dict[str, Any]:
        """Check the health of the LLM service"""
        
        status = {
            "llm_available": self.openai_client is not None and self.model is not None,
            "provider": self.llm_config.get("provider", "none"),
            "model": self.model,
            "vector_store_available": True,  # Assuming vector store is always available
            "timestamp": datetime.now().isoformat()
        }
        
        # Test LLM if available
        if status["llm_available"]:
            try:
                test_response = await self._call_llm_api("Hello, this is a health check.")
                status["llm_test_successful"] = bool(test_response)
                status["llm_response_length"] = len(test_response)
            except Exception as e:
                status["llm_test_successful"] = False
                status["llm_error"] = str(e)
        else:
            status["llm_test_successful"] = False
            status["llm_error"] = "No LLM configured"
        
        return status

