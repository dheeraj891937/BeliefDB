(define (problem ds3)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 t2 - table
    s x y - block
  )
  (:init
    (handempty c1)
    (sealed s)
    (ontable x t1)
    (on s x)
    (clear s)
    (ontable y t2)
    (clear y)
  )
  (:goal (and
    (ontable s t2)
  ))
)
