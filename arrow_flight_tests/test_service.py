import argparse
import sys

import pyarrow as pa
import pyarrow.flight as fl
from pyarrow.lib import as_buffer, frombytes, tobytes
import json

def main():
    

    client = fl.connect("grpc://0.0.0.0:8087")
    #response = client.do_get(fl.Ticket("my test data")).read_pandas() 
    #print(response)

    #data = pa.Table.from_arrays([pa.array(range(0, 10 * 1024 * 1024)), pa.array(['b']*(10*1024*1024))], names=['a', 'b'])

    data = pa.Table.from_arrays([pa.array(range(0, 10 * 1024 * 1024))], names=['a'])

    opt = fl.FlightCallOptions()

    print("Testing do_exchange")

    cmd_json = json.dumps({"cmd": "dummy_cmd", "args": {"key1": "value1"}})

    
    writer, reader = client.do_exchange(fl.FlightDescriptor.for_command(cmd_json))

    with writer:       
        writer.begin(data.schema)
        writer.write_table(data)
        writer.done_writing()
        table = reader.read_all()

    print(table)


    """

    print("Continuing with the rest ...")

    opt = fl.FlightCallOptions()

    
    writer, metadata_reader = client.do_put(fl.FlightDescriptor.for_command(cmd_json), data.schema, opt)
    writer.write_table(data, 10 * 1024 * 1024)
    writer.close()


    writer, _ = client.do_put(fl.FlightDescriptor.for_path('test1'), data.schema)
    writer.write_table(data, 10 * 1024 * 1024)
    writer.close()

    writer, metadata_reader = client.do_put(fl.FlightDescriptor.for_path('test2'), data.schema)
    writer.write_table(data, 10 * 1024 * 1024)
    writer.close()


    result1 = client.do_get(fl.Ticket(b'test1')).read_all()
    assert result1.equals(data)

    result2 = client.do_get(fl.Ticket(b'test2')).read_all()
    assert result2.equals(data)

   
    """


if __name__ == '__main__':
    main()

