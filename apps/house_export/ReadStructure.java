import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.zip.GZIPInputStream;

/** Independent native NBT reader; validates schema and emits a tab-separated block list. */
public class ReadStructure {
    static void require(boolean ok, String why) throws IOException { if(!ok) throw new IOException(why); }
    static Object value(int t, DataInputStream d) throws IOException {
        return switch(t) {
            case 3 -> d.readInt();
            case 8 -> d.readUTF();
            case 9 -> {
                int tag=d.readUnsignedByte(), size=d.readInt();
                require(size>=0 && size<=150 && (size==0 || tag!=0),"list length or type");
                List<Object> a=new ArrayList<>();
                for(int i=0;i<size;i++) a.add(value(tag,d)); yield a;
            }
            case 10 -> {
                Map<String,Object> m=new TreeMap<>();
                for(int tag;(tag=d.readUnsignedByte())!=0;) {
                    String k=d.readUTF(); require(m.put(k,value(tag,d))==null,"duplicate field");
                } yield m;
            }
            default -> throw new IOException("unexpected NBT tag "+t);
        };
    }
    public static void main(String[] args) throws IOException {
        try(DataInputStream d=new DataInputStream(new GZIPInputStream(Files.newInputStream(Path.of(args[0]))))) {
            require(d.readUnsignedByte()==10 && d.readUTF().isEmpty(),"unrecognized root");
            Map<?,?> root=(Map<?,?>)value(10,d);require(d.read()==-1,"trailing data");
            require(root.keySet().equals(Set.of("DataVersion","size","palette","blocks","entities")),"structure keys");
            require(root.get("DataVersion").equals(5023) && root.get("size").equals(List.of(5,6,5)),"26.3 board dimensions");
            require(((List<?>)root.get("entities")).isEmpty(),"unexpected entities");
            List<String> palette=new ArrayList<>();
            for(Object entry:(List<?>)root.get("palette")) {
                Map<?,?> p=(Map<?,?>)entry;String name=(String)p.get("Name");
                require(name.startsWith("minecraft:"),"namespace");
                if(p.containsKey("Properties")) {
                    Map<?,?> props=(Map<?,?>)p.get("Properties");
                    require(p.size()==2 && name.endsWith("_slab") && props.keySet().equals(Set.of("type","waterlogged")) &&
                         Set.of("top","bottom").contains(props.get("type")) && "false".equals(props.get("waterlogged")),"slab state");
                    name+="[type="+props.get("type")+",waterlogged=false]";
                } else require(p.size()==1 && !name.endsWith("_slab"),"missing state");
                require(!palette.contains(name),"duplicate palette entry");palette.add(name);
            }
            Set<List<?>> seen=new HashSet<>();Set<Integer> used=new HashSet<>();
            for(Object entry:(List<?>)root.get("blocks")) {
                Map<?,?> block=(Map<?,?>)entry;require(block.keySet().equals(Set.of("pos","state")),"block keys");
                List<?> pos=(List<?>)block.get("pos");require(pos.size()==3 && seen.add(pos),"duplicate or wrong position");
                int x=(int)pos.get(0), y=(int)pos.get(1), z=(int)pos.get(2), s=(int)block.get("state");
                require(x>=0 && x<5 && y>=0 && y<6 && z>=0 && z<5 && s>=0 && s<palette.size(),"out of range");
                used.add(s);System.out.printf("%d\t%d\t%d\t%s%n",x,y,z,palette.get(s));
            }
            require(used.size()==palette.size(),"unused palette state");
        }
    }
}
