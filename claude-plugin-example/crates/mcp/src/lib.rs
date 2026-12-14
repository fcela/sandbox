//! MCP server that connects Cowork to the onceover-remote analysis
//! service.
//!
//! Reading order: [`tools`] (what the LLM can call), [`paths`] (how a path
//! from Cowork's virtual machine becomes a file on the user's computer),
//! [`config`] (where the service address and token come from).

pub mod config;
pub mod paths;
pub mod tools;
