"""
Webhook callback service for async PDF processing.
"""

import json
import hmac
import hashlib
import logging
from typing import Optional, Dict, Any
import httpx
from pydantic import AnyUrl

logger = logging.getLogger(__name__)


class WebhookService:
    """
    Service for handling webhook callbacks.
    """
    
    def __init__(self):
        """Initialize the webhook service."""
        self.logger = logger
        self.webhook_secret = None
        self._load_webhook_secret()
    
    def _load_webhook_secret(self) -> None:
        """Load webhook secret from environment variables."""
        import os
        secret = os.getenv("WEBHOOK_SECRET")
        if secret:
            self.webhook_secret = secret
            self.logger.info("Webhook secret loaded for request signing")
        else:
            self.logger.info("No webhook secret configured")
    
    def _sign_payload(self, payload: str) -> str:
        """
        Sign payload using HMAC-SHA256.
        
        Args:
            payload: JSON payload as string
            
        Returns:
            str: HMAC signature in hex format
        """
        if not self.webhook_secret:
            return ""
        
        signature = hmac.new(
            self.webhook_secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        return f"sha256={signature}"
    
    async def send_callback(
        self, 
        callback_url: AnyUrl, 
        payload: Dict[str, Any], 
        job_id: str
    ) -> bool:
        """
        Send webhook callback with the processing results.
        
        Args:
            callback_url: URL to send the callback to
            payload: Data to send in the callback
            job_id: Job identifier for logging
            
        Returns:
            bool: True if callback was sent successfully, False otherwise
        """
        try:
            # Convert payload to JSON
            json_payload = json.dumps(payload, ensure_ascii=False)
            
            # Prepare headers
            headers = {
                "Content-Type": "application/json",
                "User-Agent": "PDF-Embedding-Service/1.0"
            }
            
            # Add signature if secret is configured
            if self.webhook_secret:
                signature = self._sign_payload(json_payload)
                headers["X-Signature"] = signature
            
            self.logger.info(f"Sending webhook callback for job {job_id} to {callback_url}")
            
            # Send the callback
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    str(callback_url),
                    content=json_payload,
                    headers=headers
                )
                
                if response.status_code < 400:
                    self.logger.info(f"Webhook callback sent successfully for job {job_id}. Status: {response.status_code}")
                    return True
                else:
                    self.logger.error(f"Webhook callback failed for job {job_id}. Status: {response.status_code}, Response: {response.text}")
                    return False
                    
        except Exception as e:
            self.logger.error(f"Failed to send webhook callback for job {job_id}: {str(e)}")
            return False
