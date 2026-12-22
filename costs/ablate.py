"""Separate two unsafe design choices. Only the audit executable is changed."""
from pathlib import Path
s=Path('work.cpp').read_text().split('int main(')[0]
def change(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
change('#define EVENTS','int ablation=0;\n#define EVENTS')
change('int lo=n,qty=0,pos[B];','bool symbolChange=false; int lo=n,qty=0,pos[B];')
change('if(z!=out.s[i]){now','if(z!=out.s[i]){symbolChange=true;now')
change('if(feature&&mode!=Unsafe)','if(feature&&(mode!=Unsafe||ablation==2))')
change('if(lo==n||mode==Order','if((mode==Unsafe?(ablation!=1&&!symbolChange):lo==n)||mode==Order')
s+=r"""
int main(){
    cout<<"model,n,T,k,id,both_any,both_final,flags_any,flags_final,stop_any,stop_final,flags_only,stop_only,overlap\n";
    for(string model:{"flat17","flat31","flat43","last17","last31","last43","line17","line31","line43"}){
        Params p("models/"+model+".txt");
        Weights<16> W(false);
        ifstream input("input/test.txt");
        auto base=make_unique<Answer<16>[]>(N);
        auto path=make_unique<Answer<16>[]>(N);
        Sample s;
        while(input>>s.n>>s.k>>s.id){
            require(s.n>=5&&s.n<=N,"length");
            s.lines.resize(s.n);
            for(auto& x:s.lines)if(!(input>>x))throw runtime_error("data");
            for(int T:{5,s.n}){
                Bill bill;Answer<16> ref{};
                recurrent<16,1,true>(p,s,T,Poll,W,ref,bill,base.get());
                cout<<model<<','<<s.n<<','<<T<<','<<s.k<<','<<s.id;
                bool bad[3];
                for(ablation=0;ablation<3;ablation++){
                    Answer<16> h{};
                    recurrent<16,1,true>(p,s,T,Unsafe,W,h,bill,path.get());
                    int first=0;
                    for(int t=0;t<T;t++){
                        require(path[t].s==base[t].s,"symbol mismatch");
                        if(!first&&!path[t].same(base[t],s.n))first=t+1;
                    }
                    bad[ablation]=!h.same(ref,s.n);
                    cout<<','<<first<<','<<bad[ablation];
                }
                cout<<','<<(bad[1]&&!bad[2])<<','<<(!bad[1]&&bad[2])<<','<<(bad[1]&&bad[2])<<'\n';
            }
        }
    }
}
"""
Path('ablation.cpp').write_text(s,encoding='utf8',newline='\n')
