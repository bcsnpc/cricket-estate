"""ADO.NET client. The signed-in Azure CLI supplies an in-memory Entra token."""
import json
import subprocess
import time
import clr
clr.AddReference('System.Data')
from System.Data.SqlClient import SqlConnection, SqlBulkCopy
from System.Data import DataTable
from System import DBNull, String, Int64, Double, Boolean

def connect(server, database):
    value = subprocess.run(['az.cmd','account','get-access-token','--resource',
                            'https://database.windows.net/','-o','json'],
                           capture_output=True, check=True)
    token = json.loads(value.stdout)['accessToken']
    connection = SqlConnection(f'Server=tcp:{server},1433;Database={database};Encrypt=True;TrustServerCertificate=False;Connection Timeout=90;')
    connection.AccessToken = token
    for attempt in range(4):
        try:
            connection.Open();return connection
        except Exception as error:
            if getattr(error,'Number',None) not in (40613,40197,40501) or attempt==3:raise
            time.sleep(15)

def execute(connection, sql, parameters=(), rows=False):
    command=connection.CreateCommand(); command.CommandText=sql; command.CommandTimeout=180
    for index,value in enumerate(parameters):
        if isinstance(value,bool):value=Boolean(value)
        elif isinstance(value,int):value=Int64(value)
        elif isinstance(value,float):value=Double(value)
        command.Parameters.AddWithValue('@p'+str(index), DBNull.Value if value is None else value)
    if not rows: return command.ExecuteNonQuery()
    reader=command.ExecuteReader(); result=[]
    try:
        while reader.Read():
            result.append({reader.GetName(i): None if reader.IsDBNull(i) else str(reader.GetValue(i))
                           for i in range(reader.FieldCount)})
    finally:reader.Close()
    return result

def bulk(connection, table, columns, rows):
    data=DataTable()
    for name in columns:data.Columns.Add(name,String)
    for record in rows:
        row=data.NewRow()
        for name,value in zip(columns,record):row[name]=DBNull.Value if value is None else str(value)
        data.Rows.Add(row)
    writer=SqlBulkCopy(connection);writer.DestinationTableName=table;writer.BulkCopyTimeout=180
    for name in columns:writer.ColumnMappings.Add(name,name)
    try:writer.WriteToServer(data)
    finally:writer.Close()
