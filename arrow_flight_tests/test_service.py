import argparse
import sys

import pyarrow as pa
import pyarrow.flight as fl


def main():
    

    client = fl.connect("grpc://192.168.68.119:33767")
    #response = client.do_get(fl.Ticket("my test data")).read_pandas() 
    #print(response)

    data = pa.Table.from_arrays([pa.array(range(0, 10 * 1024 * 1024)), pa.array(['b']*(10*1024*1024))], names=['a', 'b'])


    writer, _ = client.do_put(fl.FlightDescriptor.for_path('test1'), data.schema)
    writer.write_table(data, 10 * 1024 * 1024)
    writer.close()

    writer, _ = client.do_put(fl.FlightDescriptor.for_path('test2'), data.schema)
    writer.write_table(data, 10 * 1024 * 1024)
    writer.close()


    result1 = client.do_get(fl.Ticket(b'test1')).read_all()
    assert result1.equals(data)

    result2 = client.do_get(fl.Ticket(b'test2')).read_all()
    assert result2.equals(data)


if __name__ == '__main__':
    main()

