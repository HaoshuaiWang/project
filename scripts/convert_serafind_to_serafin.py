from data_manip.formats.selafin import Selafin

def convert_serafind_to_serafin(src_file, dst_file):
    src = Selafin(src_file)
    src.fole = {
        'name': dst_file,
        'hook': open(dst_file, 'wb'),
        'endian': src.file['endian'],
        'float': ('f', 4)  # float32
    }
    # 修正title
    src.title = src.title[:72] + 'SERAFIN '
    src.append_header_slf()
    for t in range(len(src.tags['times'])):
        src.append_core_time_slf(t)
        varsor = [v.astype('float32') for v in src.get_values(t)]
        src.append_core_vars_slf(varsor)
    src.fole['hook'].close()
    print(f"已生成float32格式的SLF文件：{dst_file}")

if __name__ == '__main__':
    convert_serafind_to_serafin('jihe.slf', 'jihe_float32.slf') 
