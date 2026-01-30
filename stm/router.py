"""
STM API router.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Optional
from loguru import logger

from .schemas import (
    STMUpdateRequest,
    STMGetRequest,
    STMClearRequest,
    STMResponse,
    STMStatusResponse
)
from .manager import STMManager
from auth.router import get_current_user_data


router = APIRouter(prefix="/stm", tags=["STM"])


# Dependency: Get STM manager
def get_stm_manager() -> STMManager:
    """Get STM manager instance."""
    return STMManager()


@router.post("/update", response_model=STMResponse)
async def update_stm(
    request: STMUpdateRequest,
    user_data: tuple = Depends(get_current_user_data),
    stm_manager: STMManager = Depends(get_stm_manager)
):
    """
    Update STM data.
    
    - Supports partial updates (merge with existing)
    - Encrypts data before storing
    - Enforces size limits
    """
    user_id, _ = user_data
    
    try:
        response = await stm_manager.update_stm(user_id, request)
        return response
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"STM update error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update STM: {str(e)}"
        )


@router.get("/get", response_model=Optional[STMResponse])
async def get_stm(
    device_id: Optional[str] = None,
    user_data: tuple = Depends(get_current_user_data),
    stm_manager: STMManager = Depends(get_stm_manager)
):
    """
    Get STM data.
    
    - If device_id provided: return that device's STM
    - If no device_id: return most recent device
    - Returns None if no STM exists
    """
    user_id, _ = user_data
    
    try:
        response = await stm_manager.get_stm(user_id, device_id)
        return response
        
    except Exception as e:
        logger.error(f"STM get error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get STM: {str(e)}"
        )


@router.delete("/clear")
async def clear_stm(
    device_id: Optional[str] = None,
    user_data: tuple = Depends(get_current_user_data),
    stm_manager: STMManager = Depends(get_stm_manager)
):
    """
    Clear STM data.
    
    - If device_id provided: clear that device only
    - If no device_id: clear all devices
    """
    user_id, _ = user_data
    
    try:
        count = await stm_manager.clear_stm(user_id, device_id)
        return {
            "message": "STM cleared successfully",
            "devices_cleared": count
        }
        
    except Exception as e:
        logger.error(f"STM clear error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to clear STM: {str(e)}"
        )


@router.get("/status", response_model=STMStatusResponse)
async def get_stm_status(
    user_data: tuple = Depends(get_current_user_data),
    stm_manager: STMManager = Depends(get_stm_manager)
):
    """
    Get STM status.
    
    - Shows all devices with STM
    - Size information
    - Last updated timestamps
    """
    user_id, _ = user_data
    
    try:
        response = await stm_manager.get_status(user_id)
        return response
        
    except Exception as e:
        logger.error(f"STM status error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get STM status: {str(e)}"
        )
