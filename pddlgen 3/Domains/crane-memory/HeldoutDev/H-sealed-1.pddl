(define (problem ds1)
  (:domain crane-memory)
  (:objects
    c1 c2 - crane
    t1 t2 - table
    s x y - block
  )
  (:init
    (handempty c1)
    (handempty c2)
    (sealed s)
    (ontable s t1)
    (ontable y t1)
    (clear s)
    (clear y)
    (ontable x t2)
    (clear x)
  )
  (:goal (and
    (on s x)
  ))
)
