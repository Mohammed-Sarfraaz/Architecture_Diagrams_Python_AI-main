"""
Azure Architecture Diagram Generator for Terraform Demo
Generates PNG, DOT, and Draw.io format diagrams from terraform-demo/main.tf
20 resources: VNet, Subnets, NSGs, VM, Storage, Key Vault, App Service, SQL, Log Analytics, App Insights
"""

import subprocess
import os
from diagrams import Diagram, Cluster, Edge
from diagrams.azure.compute import VM, AppServices
from diagrams.azure.network import (
    VirtualNetworks, Subnets, PublicIpAddresses,
    NetworkSecurityGroupsClassic, NetworkInterfaces
)
from diagrams.azure.storage import StorageAccounts
from diagrams.azure.security import KeyVaults
from diagrams.azure.database import SQLServers, SQLDatabases
from diagrams.azure.analytics import LogAnalyticsWorkspaces
from diagrams.azure.devops import ApplicationInsights
from diagrams.onprem.client import Users

# Graph attributes for clean layout
graph_attr = {
    "splines": "ortho",
    "nodesep": "0.8",
    "ranksep": "1.2",
    "fontsize": "14",
    "bgcolor": "white",
    "pad": "0.5",
    "compound": "true"
}

# Cluster attributes for different tiers
vnet_cluster_attr = {
    "fontsize": "14",
    "bgcolor": "#E8F4F8",
    "style": "dashed",
    "margin": "25"
}

app_subnet_attr = {
    "fontsize": "12",
    "bgcolor": "#E3F2FD",
    "style": "rounded",
    "margin": "15"
}

db_subnet_attr = {
    "fontsize": "12",
    "bgcolor": "#FFF3E0",
    "style": "rounded",
    "margin": "15"
}

security_cluster_attr = {
    "fontsize": "13",
    "bgcolor": "#F3E5F5",
    "style": "rounded",
    "margin": "15"
}

monitoring_cluster_attr = {
    "fontsize": "13",
    "bgcolor": "#E8F5E9",
    "style": "rounded",
    "margin": "15"
}

# Create the diagram
with Diagram(
    "Terraform Demo Architecture (20 Resources)",
    filename="diagrams/terraform_demo_arch",
    outformat=["png", "dot"],
    show=False,
    direction="TB",
    graph_attr=graph_attr
):
    
    # External users
    users = Users("Users")
    
    # VNet container with all internal resources
    with Cluster("VNet: sc-demo-arch-vnet (10.10.0.0/16)", graph_attr=vnet_cluster_attr):
        
        # App Subnet
        with Cluster("Subnet: sc-demo-arch-snet-app (10.10.1.0/24)", graph_attr=app_subnet_attr):
            nsg_app = NetworkSecurityGroupsClassic("sc-demo-arch-nsg-app\n(Allow HTTP)")
            nic_vm = NetworkInterfaces("sc-demo-arch-vm-nic")
            vm = VM("sc-demo-arch-vm01\n(Linux Standard_B2s)")
            pip_vm = PublicIpAddresses("sc-demo-arch-vm-pip")
        
        # Database Subnet
        with Cluster("Subnet: sc-demo-arch-snet-db (10.10.2.0/24)", graph_attr=db_subnet_attr):
            nsg_db = NetworkSecurityGroupsClassic("sc-demo-arch-nsg-db\n(Allow SQL from App)")
            sql_server = SQLServers("sc-demo-arch-sqlsrv")
            sql_db = SQLDatabases("sc-demo-arch-sqldb\n(GP_S_Gen5_2)")
        
        # App Service (VNet integrated)
        with Cluster("App Service", graph_attr=security_cluster_attr):
            asp = AppServices("sc-demo-arch-asp\n(Linux P1v3)")
            webapp = AppServices("sc-demo-arch-webapp\n(Python 3.11)")
    
    # Security & Storage (external to VNet)
    with Cluster("Security & Storage"):
        kv = KeyVaults("sc-demo-arch-kv01")
        sa = StorageAccounts("scdemoarchstorage01")
    
    # Monitoring (external to VNet)
    with Cluster("Monitoring", graph_attr=monitoring_cluster_attr):
        law = LogAnalyticsWorkspaces("sc-demo-arch-law\n(PerGB2018, 30 days)")
        appi = ApplicationInsights("sc-demo-arch-appi")
    
    # Connection flows
    # User to VM
    users >> Edge(label="SSH/RDP") >> pip_vm >> nic_vm >> vm
    
    # VM to SQL Database
    vm >> Edge(label="SQL Port 1433") >> sql_db
    
    # VM to Storage and Key Vault
    vm >> Edge(label="Access") >> sa
    vm >> Edge(label="Secrets") >> kv
    
    # SQL Server to Database
    sql_server >> Edge(label="hosts") >> sql_db
    
    # App Service to SQL
    webapp >> Edge(label="SQL") >> sql_db
    
    # App Service to Storage
    webapp >> Edge(label="Blobs") >> sa
    
    # App Service to Key Vault
    webapp >> Edge(label="Secrets") >> kv
    
    # Monitoring connections
    vm >> Edge(label="Logs", style="dotted", color="green") >> law
    webapp >> Edge(label="Logs", style="dotted", color="green") >> law
    sql_db >> Edge(label="Logs", style="dotted", color="green") >> law
    sa >> Edge(label="Logs", style="dotted", color="green") >> law
    
    webapp >> Edge(label="Metrics", style="dotted", color="blue") >> appi
    vm >> Edge(label="Metrics", style="dotted", color="blue") >> appi
    
    appi >> Edge(label="Workspace") >> law

print("✓ Diagram definition created.")

# Ensure diagrams directory exists
os.makedirs("diagrams", exist_ok=True)

# The Diagram context manager already generates the .dot and .png files
print("✓ PNG and DOT files generated in diagrams/")

# Convert DOT to Draw.io format
try:
    subprocess.run([
        "graphviz2drawio", 
        "diagrams/terraform_demo_arch.dot", 
        "-o", 
        "diagrams/terraform_demo_arch.drawio"
    ], check=True, capture_output=True, text=True)
    print("✓ Draw.io file generated: diagrams/terraform_demo_arch.drawio")
except subprocess.CalledProcessError as e:
    print(f"✗ Failed to convert to Draw.io format: {e.stderr}")
except FileNotFoundError:
    print("✗ 'graphviz2drawio' command not found. Please ensure it is installed and in your PATH.")
except Exception as e:
    print(f"An unexpected error occurred: {e}")

print("\nGenerated files:")
print("  - diagrams/terraform_demo_arch.png")
print("  - diagrams/terraform_demo_arch.dot")
print("  - diagrams/terraform_demo_arch.drawio")
print("\nArchitecture Summary (20 Terraform Resources):")
print("  Networking: 1 VNet, 2 Subnets, 2 NSGs, 1 NIC, 1 Public IP")
print("  Compute: 1 Linux VM, 1 App Service Plan, 1 Web App")
print("  Database: 1 SQL Server, 1 SQL Database")
print("  Storage: 1 Storage Account")
print("  Security: 1 Key Vault")
print("  Monitoring: 1 Log Analytics Workspace, 1 Application Insights")
